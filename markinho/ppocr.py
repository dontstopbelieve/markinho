# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
"""OCR PP-OCR (modelos da PaddlePaddle, Apache-2.0) rodando no OpenCV, sem ONNX Runtime e sem RapidOCR.

Por que é nosso: o ONNX Runtime oficial manda telemetria para a Microsoft (Linux/macOS a partir da 1.29, ao ser
importado; Windows pelo registro de eventos do sistema) e o RapidOCR traz código para baixar modelos da
internet. O Markinho não pode ter nada que fale para fora, então as três etapas do PP-OCR são feitas aqui,
a partir da descrição pública do método:

1. **Achar as linhas** (detector DB): o modelo devolve, para cada ponto da imagem, a chance de ser texto; as
   áreas acima do limite viram retângulos (levemente alargados, como o método pede).
2. **Recortar** cada retângulo, endireitado, na altura que o reconhecedor espera (48 px).
3. **Ler** (reconhecedor SVTR + CTC): o modelo dá, para cada fatia da linha, a letra mais provável; letras
   repetidas seguidas e o “vazio” saem, o resto é o texto.

Só usa o OpenCV (Apache-2.0) e o NumPy, que o Markinho já traz. Nenhum código de terceiros copiado.
"""
from __future__ import annotations

import math
import threading
from dataclasses import dataclass
from pathlib import Path

# parâmetros publicados do PP-OCR para estes modelos
DET_LIMIT_SIDE = 736          # o lado menor da imagem vai a pelo menos 736 px
MAX_SIDE = 2000               # e o lado maior a no máximo 2000 px
DET_THRESH = 0.3              # ponto com chance ≥ 0,3 é texto
BOX_THRESH = 0.5              # retângulo com chance média < 0,5 é descartado
UNCLIP_RATIO = 1.6            # quanto alargar o retângulo (o detector marca só o miolo das letras)
MAX_CANDIDATES = 1000
REC_HEIGHT = 48
REC_MIN_WIDTH = 320
REC_BATCH = 6
TEXT_SCORE = 0.5              # linha lida com confiança < 0,5 é descartada


@dataclass
class Line:
    box: list[tuple[float, float]]       # 4 cantos (sentido horário, começando no de cima à esquerda)
    text: str
    score: float


class PPOCR:
    """Detector + reconhecedor carregados uma vez; ``__call__(imagem RGB numpy) -> list[Line]``."""

    def __init__(self, det_path: Path, rec_path: Path, dict_path: Path, det_conf: Path | None = None):
        import cv2

        self._cv2 = cv2
        # parâmetros do detector: os do próprio modelo (inference.yml publicado com ele), se houver
        self.mean, self.std = (0.5, 0.5, 0.5), (0.5, 0.5, 0.5)
        self.thresh, self.box_thresh, self.unclip, self.max_cand = DET_THRESH, BOX_THRESH, UNCLIP_RATIO, MAX_CANDIDATES
        if det_conf is not None and Path(det_conf).is_file():
            self._read_conf(Path(det_conf))
        self.det = cv2.dnn.readNetFromONNX(str(det_path))
        self.rec = cv2.dnn.readNetFromONNX(str(rec_path))
        chars = Path(dict_path).read_text(encoding="utf-8").splitlines()
        self.chars = ["", *chars, " "]          # 0 = “vazio” do CTC; o espaço vem por último
        self._lock = threading.Lock()

    def _read_conf(self, path: Path) -> None:
        import yaml

        conf = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        post = conf.get("PostProcess") or {}
        self.thresh = float(post.get("thresh", self.thresh))
        self.box_thresh = float(post.get("box_thresh", self.box_thresh))
        self.unclip = float(post.get("unclip_ratio", self.unclip))
        self.max_cand = int(post.get("max_candidates", self.max_cand))
        for op in (conf.get("PreProcess") or {}).get("transform_ops") or []:
            norm = (op or {}).get("NormalizeImage") if isinstance(op, dict) else None
            if norm:
                self.mean, self.std = tuple(norm["mean"]), tuple(norm["std"])

    # ------------------------------------------------------------------ detecção
    def _det_input(self, img):
        import numpy as np

        cv2 = self._cv2
        h, w = img.shape[:2]
        ratio = 1.0
        if min(h, w) < DET_LIMIT_SIDE:
            ratio = DET_LIMIT_SIDE / min(h, w)
        if max(h, w) * ratio > MAX_SIDE:
            ratio = MAX_SIDE / max(h, w)
        nh = max(32, int(round(h * ratio / 32)) * 32)
        nw = max(32, int(round(w * ratio / 32)) * 32)
        x = cv2.resize(img, (nw, nh)).astype("float32")[:, :, ::-1]     # o modelo espera BGR
        x = (x / 255.0 - np.array(self.mean, "float32")) / np.array(self.std, "float32")
        return np.ascontiguousarray(x.transpose(2, 0, 1)[None]), (h / nh, w / nw)

    def detect(self, img) -> list:
        import numpy as np

        cv2 = self._cv2
        x, (sy, sx) = self._det_input(img)
        self.det.setInput(x)
        prob = self.det.forward()[0, 0]
        mask = (prob > self.thresh).astype("uint8")
        mask = cv2.dilate(mask, np.ones((2, 2), "uint8"))
        contours, _ = cv2.findContours(mask, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
        boxes = []
        H, W = img.shape[:2]
        for c in contours[:self.max_cand]:
            rect = cv2.minAreaRect(c)
            if min(rect[1]) < 3:
                continue
            if self._score(prob, c) < self.box_thresh:
                continue
            (cx, cy), (rw, rh), ang = rect
            # alargar: distância = área × razão ÷ perímetro, para todos os lados
            d = rw * rh * self.unclip / (2 * (rw + rh))
            rw, rh = rw + 2 * d, rh + 2 * d
            if min(rw, rh) < 5:
                continue
            pts = cv2.boxPoints(((cx, cy), (rw, rh), ang))
            pts[:, 0] = np.clip(pts[:, 0] * sx, 0, W - 1)
            pts[:, 1] = np.clip(pts[:, 1] * sy, 0, H - 1)
            boxes.append(_order(pts))
        return _reading_order(boxes)

    def _score(self, prob, contour) -> float:
        """Chance média dentro do contorno (no retângulo que o envolve, só os pontos do contorno)."""
        import numpy as np

        cv2 = self._cv2
        x, y, w, h = cv2.boundingRect(contour)
        m = np.zeros((h, w), "uint8")
        cv2.fillPoly(m, [contour.reshape(-1, 2) - [x, y]], 1)
        return float(cv2.mean(prob[y:y + h, x:x + w], m)[0])

    # ------------------------------------------------------------------ leitura
    def _crop(self, img, box):
        import numpy as np

        cv2 = self._cv2
        p = np.array(box, "float32")
        w = int(max(np.linalg.norm(p[0] - p[1]), np.linalg.norm(p[2] - p[3])))
        h = int(max(np.linalg.norm(p[0] - p[3]), np.linalg.norm(p[1] - p[2])))
        w, h = max(w, 1), max(h, 1)
        dst = np.array([[0, 0], [w, 0], [w, h], [0, h]], "float32")
        out = cv2.warpPerspective(img, cv2.getPerspectiveTransform(p, dst), (w, h),
                                  borderMode=cv2.BORDER_REPLICATE, flags=cv2.INTER_CUBIC)
        if h / w >= 1.5:                                   # linha em pé: deita para ler
            out = np.rot90(out)
        return out

    def recognize(self, crops) -> list[tuple[str, float]]:
        import numpy as np

        cv2 = self._cv2
        order = sorted(range(len(crops)), key=lambda i: crops[i].shape[1] / crops[i].shape[0])
        res: list[tuple[str, float]] = [("", 0.0)] * len(crops)
        for b in range(0, len(order), REC_BATCH):
            idx = order[b:b + REC_BATCH]
            ratio = max(REC_MIN_WIDTH / REC_HEIGHT, max(crops[i].shape[1] / crops[i].shape[0] for i in idx))
            width = int(REC_HEIGHT * ratio)
            batch = np.zeros((len(idx), 3, REC_HEIGHT, width), "float32")
            for k, i in enumerate(idx):
                c = crops[i]
                nw = min(width, int(math.ceil(REC_HEIGHT * c.shape[1] / c.shape[0])))
                x = cv2.resize(c, (max(nw, 1), REC_HEIGHT)).astype("float32")[:, :, ::-1]
                batch[k, :, :, :nw] = ((x / 255.0 - 0.5) / 0.5).transpose(2, 0, 1)
            self.rec.setInput(batch)
            out = self.rec.forward()
            for k, i in enumerate(idx):
                res[i] = self._ctc(out[k])
        return res

    def _ctc(self, probs) -> tuple[str, float]:
        ids = probs.argmax(-1)
        best = probs.max(-1)
        text, scores, prev = [], [], -1
        for t, k in enumerate(ids):
            k = int(k)
            if k != prev and k != 0 and k < len(self.chars):
                text.append(self.chars[k])
                scores.append(float(best[t]))
            prev = k
        return "".join(text), (sum(scores) / len(scores) if scores else 0.0)

    def __call__(self, img) -> list[Line]:
        """Imagem RGB (numpy, altura × largura × 3) → linhas lidas, na ordem de leitura."""
        with self._lock:                         # uma página por vez: o OpenCV já usa todos os núcleos
            boxes = self.detect(img)
            if not boxes:
                return []
            reads = self.recognize([self._crop(img, b) for b in boxes])
        return [Line([tuple(map(float, p)) for p in b], t, s) for b, (t, s) in zip(boxes, reads)
                if t.strip() and s >= TEXT_SCORE]


def _order(pts):
    """4 cantos → de cima à esquerda, de cima à direita, de baixo à direita, de baixo à esquerda."""
    import numpy as np

    pts = pts[np.argsort(pts[:, 0])]
    left, right = pts[:2], pts[2:]
    tl, bl = left[np.argsort(left[:, 1])]
    tr, br = right[np.argsort(right[:, 1])]
    return np.array([tl, tr, br, bl], "float32")


def _reading_order(boxes):
    """De cima para baixo; na mesma altura (diferença < 10 px), da esquerda para a direita."""
    boxes = sorted(boxes, key=lambda b: (b[0][1], b[0][0]))
    for i in range(len(boxes) - 1):
        for j in range(i, -1, -1):
            if abs(boxes[j + 1][0][1] - boxes[j][0][1]) < 10 and boxes[j + 1][0][0] < boxes[j][0][0]:
                boxes[j], boxes[j + 1] = boxes[j + 1], boxes[j]
            else:
                break
    return boxes

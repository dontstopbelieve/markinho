# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 dontstopbelieve — Markinho
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import cm
def cpf(base):
    d=[int(c) for c in base]
    for n in (10,11):
        s=sum(x*w for x,w in zip(d,range(n,1,-1))); r=(s*10)%11; d.append(0 if r==10 else r)
    s="".join(map(str,d)); return f"{s[:3]}.{s[3:6]}.{s[6:9]}-{s[9:]}"
C1=cpf("529982247"); C2=cpf("111444777")
ss=getSampleStyleSheet(); b=ParagraphStyle("b",parent=ss["BodyText"],fontName="Times-Roman",fontSize=11,leading=15,spaceAfter=6)
h1=ParagraphStyle("h1",parent=ss["Title"],fontName="Helvetica-Bold",fontSize=18); h2=ParagraphStyle("h2",parent=ss["Heading2"],fontName="Helvetica-Bold",fontSize=13)
doc=SimpleDocTemplate("contrato_servicos.pdf",pagesize=A4,leftMargin=2.3*cm,rightMargin=2.3*cm,topMargin=2*cm,bottomMargin=2*cm,title="Contrato")
st=[Paragraph("Contrato de Prestação de Serviços",h1),
 Paragraph(f"Contrato celebrado entre <b>Ana Beatriz Souza</b> (CPF {C1}), e-mail ana.souza@example.com, telefone (11) 98765-4321, doravante <b>Contratante</b>, e <b>Carlos Mendes</b> (CPF {C2}), doravante <b>Consultor</b>.",b),
 Paragraph("1. Objeto",h2),
 Paragraph("O Consultor revisará os contratos da Contratante, preparará um parecer escrito e participará de até três reuniões. Todos os documentos são sigilosos e não podem ser compartilhados com terceiros.",b),
 Paragraph("2. Honorários e prazos",h2),
 Paragraph("Os pagamentos seguem a tabela abaixo. Atrasos têm juros de 1% ao mês.",b)]
t=Table([["Etapa","Entrega","Prazo","Valor (R$)"],["1","Revisão dos contratos","15/01/2027","4.500,00"],["2","Parecer escrito","05/02/2027","3.200,00"],["3","Reuniões (até 3)","28/02/2027","1.800,00"],["","","Total","9.500,00"]],colWidths=[1.6*cm,6*cm,3.2*cm,3.4*cm])
t.setStyle(TableStyle([("FONT",(0,0),(-1,0),"Helvetica-Bold",10),("FONT",(0,1),(-1,-1),"Helvetica",10),("GRID",(0,0),(-1,-1),0.5,colors.grey),("BACKGROUND",(0,0),(-1,0),colors.HexColor("#e8eef6")),("FONT",(2,-1),(-1,-1),"Helvetica-Bold",10),("ALIGN",(3,0),(3,-1),"RIGHT")]))
st+= [t,Spacer(1,10),Paragraph("3. Sigilo",h2),
 Paragraph("Os dados pessoais deste contrato são tratados apenas para a sua execução, conforme a Lei Geral de Proteção de Dados (LGPD).",b),
 Spacer(1,24),Paragraph("São Paulo, 4 de dezembro de 2026.",b)]
doc.build(st); print(C1,C2)

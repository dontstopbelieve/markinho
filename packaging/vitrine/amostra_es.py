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
doc=SimpleDocTemplate("contrato_servicios.pdf",pagesize=A4,leftMargin=2.3*cm,rightMargin=2.3*cm,topMargin=2*cm,bottomMargin=2*cm,title="Contrato")
st=[Paragraph("Contrato de Prestación de Servicios",h1),
 Paragraph(f"Contrato celebrado entre <b>Ana Beatriz Souza</b> (CPF {C1}), correo ana.souza@example.com, teléfono +55 11 98765-4321, en adelante la <b>Contratante</b>, y <b>Carlos Mendes</b> (CPF {C2}), en adelante el <b>Consultor</b>.",b),
 Paragraph("1. Objeto",h2),
 Paragraph("El Consultor revisará los contratos de la Contratante, preparará un informe escrito y participará en hasta tres reuniones. Todos los documentos son confidenciales y no pueden compartirse con terceros.",b),
 Paragraph("2. Honorarios y plazos",h2),
 Paragraph("Los pagos siguen la tabla siguiente. Los atrasos generan intereses del 1% mensual.",b)]
t=Table([["Etapa","Entrega","Plazo","Importe (R$)"],["1","Revisión de contratos","15/01/2027","4.500,00"],["2","Informe escrito","05/02/2027","3.200,00"],["3","Reuniones (hasta 3)","28/02/2027","1.800,00"],["","","Total","9.500,00"]],colWidths=[1.6*cm,6*cm,3.2*cm,3.4*cm])
t.setStyle(TableStyle([("FONT",(0,0),(-1,0),"Helvetica-Bold",10),("FONT",(0,1),(-1,-1),"Helvetica",10),("GRID",(0,0),(-1,-1),0.5,colors.grey),("BACKGROUND",(0,0),(-1,0),colors.HexColor("#e8eef6")),("FONT",(2,-1),(-1,-1),"Helvetica-Bold",10),("ALIGN",(3,0),(3,-1),"RIGHT")]))
st+= [t,Spacer(1,10),Paragraph("3. Confidencialidad",h2),
 Paragraph("Los datos personales de este contrato se tratan solo para su ejecución, conforme a la LGPD brasileña y al RGPD.",b),
 Spacer(1,24),Paragraph("São Paulo, 4 de diciembre de 2026.",b)]
doc.build(st); print(C1,C2)

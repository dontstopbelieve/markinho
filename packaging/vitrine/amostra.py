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
doc=SimpleDocTemplate("service_agreement.pdf",pagesize=A4,leftMargin=2.3*cm,rightMargin=2.3*cm,topMargin=2*cm,bottomMargin=2*cm,title="Service Agreement")
st=[Paragraph("Consulting Services Agreement",h1),
 Paragraph(f"This agreement is made between <b>Ana Beatriz Souza</b> (CPF {C1}), e-mail ana.souza@example.com, phone +55 11 98765-4321, hereinafter the <b>Client</b>, and <b>Carlos Mendes</b> (CPF {C2}), hereinafter the <b>Consultant</b>.",b),
 Paragraph("1. Scope",h2),
 Paragraph("The Consultant will review the Client's contracts, prepare a written report and attend up to three meetings. All documents remain confidential and must not be shared with third parties.",b),
 Paragraph("2. Fees and schedule",h2),
 Paragraph("Payments follow the table below. Late payments accrue interest of 1% per month.",b)]
t=Table([["Phase","Deliverable","Due date","Amount (R$)"],["1","Contract review","15/01/2027","4,500.00"],["2","Written report","05/02/2027","3,200.00"],["3","Meetings (up to 3)","28/02/2027","1,800.00"],["","","Total","9,500.00"]],colWidths=[1.6*cm,6*cm,3.2*cm,3.4*cm])
t.setStyle(TableStyle([("FONT",(0,0),(-1,0),"Helvetica-Bold",10),("FONT",(0,1),(-1,-1),"Helvetica",10),("GRID",(0,0),(-1,-1),0.5,colors.grey),("BACKGROUND",(0,0),(-1,0),colors.HexColor("#e8eef6")),("FONT",(2,-1),(-1,-1),"Helvetica-Bold",10),("ALIGN",(3,0),(3,-1),"RIGHT")]))
st+= [t,Spacer(1,10),Paragraph("3. Confidentiality",h2),
 Paragraph("Personal data in this agreement is processed only for its execution, in accordance with the Brazilian General Data Protection Law (LGPD) and the GDPR.",b),
 Spacer(1,24),Paragraph("São Paulo, 4 December 2026.",b)]
doc.build(st); print(C1,C2)

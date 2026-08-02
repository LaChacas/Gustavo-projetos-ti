from pathlib import Path
from openpyxl import load_workbook
from PyPDF2 import PdfReader, PdfWriter
import shutil
import smtplib
from email.message import EmailMessage
from email.mime.image import MIMEImage
import os

#>> Caminhos principais
caminhoPastas = Path(os.getenv("COMPROVANTES_INPUT_DIR", "entrada"))
caminhoBackupMultas = Path(os.getenv("COMPROVANTES_BACKUP_DIR", "backup"))
caminhoComprovantes = Path(os.getenv("COMPROVANTES_OUTPUT_DIR", "saida"))
#caminhoImagens = Path(os.getenv("COMPROVANTES_IMAGES_DIR", "imagens"))

#>> Relatórios
pastasProcess = []
pastasPuladas = {}

#>> Buscar pastas com sufixos 'CP* OK' e 'CP* REND OK'
pastaCP = [p for p in caminhoPastas.glob("CP* OK") if p.is_dir()]
pastasRend = [p for p in caminhoPastas.glob("CP* REND") if p.is_dir()]

#>> Função para processar pastas 'CP* OK'
def processarCp(pasta):
    numeroCP = pasta.name.replace("OK", "").strip()
    arquivoCpPdf = pasta / f"{numeroCP}.pdf"
    arquivoComprovante = pasta / "COMPROVANTES.pdf"
    arquivoCpExcel = pasta / f"{numeroCP}.xlsx"
    
    #>> Valida arquivos obrigatórios
    if not (arquivoCpPdf.exists() and arquivoComprovante.exists() and arquivoCpExcel.exists()):
        return False, print("Arquivos obrigatórios não encontrados.")

    #>> Valida o nome dos arquivos
    if arquivoCpPdf.stem != numeroCP or arquivoCpExcel.stem != numeroCP:
        return False, print("Nome dos arquivos não corresponde ao número da CP.")
    
    pastaSaida = caminhoComprovantes / numeroCP
    
    #>> Valida se a pasta ja existe em 'Guias Com Comprovante'
    if pastaSaida.exists():
        return False,print("Pasta de comprovantes já existe.", "CP:", numeroCP)

    #>> Instancia o Excel
    arqExcel = load_workbook(arquivoCpExcel)
    planilhaExcel = arqExcel.active
    
    #>> Armazenando todos os valore do excel em uma lista
    linhasExcel = [r for r in planilhaExcel.iter_rows(values_only=True) if r and r[0]]
    
    #>> Abrir os PDFs usando PyPDF2
    pdfCpReader = PdfReader(str(arquivoCpPdf))
    pdfCompReader = PdfReader(str(arquivoComprovante))
    
    #>> Verifica se a quantidade de linhas e compativel com os pdfs
    if len(linhasExcel) != len(pdfCpReader.pages) or len(pdfCpReader.pages) != len(pdfCompReader.pages):
        arqExcel.close()
        return False, print(f"Contagem difere: Excel={len(linhasExcel)}, CP={len(pdfCpReader.pages)}, "
                       f"Comp={len(pdfCompReader.pages)}.")

    #>> Criar uma pasta de backup específico para cada pasta
    pastaSaidaBacukp = caminhoBackupMultas / numeroCP
    shutil.copytree(pasta, pastaSaidaBacukp, dirs_exist_ok=True)
    
    #>> Cria a pasta de Saida 
    pastaSaida.mkdir(exist_ok=True)
    
    #>> Copiar o arquivo Excel para a pasta de comprovantes
    shutil.copy(arquivoCpExcel, pastaSaida / arquivoCpExcel.name)

    #>> Monta arquivos combinados
    for idx, (row,) in enumerate(linhasExcel, start=1):
        nome = row
        pdfUnificado = PdfWriter()
        pdfUnificado.add_page(pdfCpReader.pages[idx-1])
        pdfUnificado.add_page(pdfCompReader.pages[idx-1])
        pdfFinal = pastaSaida / f"{nome}.pdf"
        with open(pdfFinal, 'wb') as f:
            pdfUnificado.write(f)

    arqExcel.close()
    shutil.rmtree(pasta)
    return True, None

# Função para processar pastas 'CP* REND OK'
def processarRend(pasta):
    numeroCP = pasta.name.replace("REND", "").strip()
    arquivoPdf = next(p for p in pasta.iterdir() if p.suffix.lower() == ".pdf")
    arquivoExcel = next(p for p in pasta.iterdir() if p.suffix.lower() in (".xlsx", ".xls"))

    #>> Verifica se todos os arquivos obrigatórios existem
    if not (arquivoPdf.exists() and arquivoExcel.exists()):
        return False, print("Arquivos obrigatórios não encontrados.")
      
    pastaSaida = caminhoComprovantes / numeroCP
    
    #>> Valida se a pasta ja existe em 'Guias Com Comprovante'
    if pastaSaida.exists():
        return False,print("Pasta de comprovantes já existe.")
      
    #>> Instancia o Excel
    arqExcel = load_workbook(arquivoExcel)
    planilhaExcel = arqExcel.active
    
    #>> Armazenando todos os valore do excel em uma lista
    linhasExcel = [r for r in planilhaExcel.iter_rows(values_only=True) if r and r[0]]
    
    #>> Abrir os PDFs usando PyPDF2
    pdfCpReader = PdfReader(str(arquivoPdf))
    
    #>> Verifica se a quantidade de linhas e compativel com o pdf
    totalPages = len(pdfCpReader.pages)
    if len(linhasExcel) != totalPages:
        arqExcel.close()
        return False, print(f"Quantidade de nomes ({len(linhasExcel)}) difere de páginas do PDF ({totalPages}).")

    #>> Criar uma pasta de backup específico para cada pasta
    pastaSaidaBacukp = caminhoBackupMultas / numeroCP
    shutil.copytree(pasta, pastaSaidaBacukp, dirs_exist_ok=True)
    
    #>> Cria a pasta de Saida 
    pastaSaida.mkdir(exist_ok=True)
    
    #>> Copiar o arquivo Excel para a pasta de comprovantes
    shutil.copy(arquivoExcel, pastaSaida / arquivoExcel.name)

    #>> Extrai e renomeia página a página
    for idx, (row,) in enumerate(linhasExcel, start=1):
        nome = row
        pdfUnificado = PdfWriter()
        pdfUnificado.add_page(pdfCpReader.pages[idx-1])
        pdfFinal = pastaSaida / f"{nome}.pdf"
        with open(pdfFinal, 'wb') as f:
            pdfUnificado.write(f)

    arqExcel.close()
    shutil.rmtree(pasta)
    return True, None

# Processamento geral
for pasta in pastaCP:
    ok, msg = processarCp(pasta)
    if ok:
        pastasProcess.append(pasta.name)
    else:
        pastasPuladas[pasta.name] = msg

for pasta in pastasRend:
    ok, msg = processarRend(pasta)
    if ok:
        pastasProcess.append(pasta.name)
    else:
        pastasPuladas[pasta.name] = msg
    
    
#>> ----------------- Envia Email -----------------  

def anexarImagem (msg, caminhoImagem, cid):
    
    with open (caminhoImagem, "rb") as img:
        imagem = MIMEImage(img.read())
        imagem.add_header("Content-ID", f"<{cid}>")
        imagem.add_header("Content-Disposition", "inline", filename=f"{cid}.png")
        msg.attach(imagem)
        
assinaturaHtml = """
<table style="width: 100%; max-width: 600px;">   
    <tr>
      <td style="padding: 2px; text-align: center;">
        <img src="cid:logoEmpresa" alt="Logo" style="width: 150px; height: auto; display: block;">
      </td>
      <td style="padding: 10px;">
        <p style="margin: 0; font-family: Verdana; font-size: 11px; font-weight: bold; color: #080808;">Robo Dukar</p>
        <p style="margin: 0; font-family: Verdana; font-size: 11px; color: #000000;">(31) 2555 7850</p>
        <p style="margin: 0; font-family: Verdana; font-size: 11px; color: #608aff;"><u>automacao@empresa.com.br</u></p>
        <p style="margin: 0; font-family: Verdana; font-size: 10px; font-weight: bold; color: #000000;">Email gerado automaticamente</p>
      </td>
    </tr>
    <tr>
      <td colspan="2" style="padding: 10px; text-align: center;">
        <img src="cid:linhaSeparadora" alt="Linha" style="width: 450px; height: auto; display: block;">
      </td>
    </tr>
    <tr>
      <td colspan="3" style=" text-align: center;">
        <p style="margin: 0; font-family: Verdana; font-size: 10px; font-weight: bold; color: #000000;">Assinatura corporativa configuravel</p>
      </td>
    </tr>
</table>
"""

body = """
<p>Relatório de Processamento de Pastas:</p>
<p>Pastas processadas com sucesso:</p>
<ul>
"""

for folder in pastasProcess:
    body += f"<li>{folder}</li>"
    
body += "</ul><p>Pastas não processadas (motivo):</p><ul>"

for folder, msg in pastasPuladas.items():
    body += f"<li>{folder}: {msg}</li>"
    
body += "</ul>" + assinaturaHtml

#>> Configuração do e-mail
msgEmail = EmailMessage()
msgEmail['Subject'] = 'Relatório de Processamento de Pastas'
msgEmail['From'] = os.getenv("SMTP_FROM", "automacao@empresa.com.br")
msgEmail['To'] = os.getenv("SMTP_TO", "destinatario@empresa.com.br")
msgEmail.set_content("Seu e-mail não suporta HTML. Verifique em um cliente compatível.")
msgEmail.add_alternative(body, subtype="html")

#>> Caminhos das imagens
#imgLogo = caminhoImagens/ "logo.png"
#imgLinha = caminhoImagens / "linha.png"

#>> Anexar imagens ao e-mail
#anexarImagem(msgEmail, imgLogo, "logoEmpresa")
#anexarImagem(msgEmail, imgLinha, "linhaSeparadora")

#>> Configuração do servidor SMTP
smtpServer = os.getenv("SMTP_SERVER", "smtp.empresa.com.br")
smtpPort = int(os.getenv("SMTP_PORT", "465"))
userName = os.getenv("SMTP_USERNAME", "automacao@empresa.com.br")
password = os.getenv("SMTP_PASSWORD", "")

if not password:
    raise RuntimeError("Configure SMTP_PASSWORD antes de enviar o relatorio por e-mail.")

#>> Envia o e-mail com o relatório
with smtplib.SMTP_SSL(smtpServer, smtpPort) as server:
    server.login(userName, password)
    server.send_message(msgEmail)

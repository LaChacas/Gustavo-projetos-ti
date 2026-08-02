import argparse
import imaplib
import re
import os
import json
import email
import base64
import unicodedata
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone, timedelta
from collections import defaultdict
from pathlib import Path
from threading import Lock
from email.header import decode_header
from email.utils import parsedate_to_datetime

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter


CAMINHO_PLANILHAS = os.getenv("EMAIL_OUTPUT_DIR", "outputs")
SAIDA_PADRAO = "QUANTITATIVO EMAIL SEMINOVOS.xlsx"
MAX_CONEXOES_IMAP = 6
TAMANHO_LOTE_FETCH = 200

caminho_final = os.path.join (CAMINHO_PLANILHAS, SAIDA_PADRAO)

REMETENTES_IGNORADOS = {
    "bpms@prodemge.gov.br",
    "mailer-daemon@empresa.com.br",
}

# Pastas IMAP a ignorar completamente (lixeira, spam, rascunhos)
PASTAS_IGNORAR = ["inbox.trash", "trash", "spam", "draft", "junk", "lixo", "rascunho", "concluido", "concluidos", "concluded", "done"]

# Pastas IMAP de e-mails enviados (lidas, mas marcadas como "enviado")
PASTAS_ENVIADOS = ["sent", "enviados", "sent items", "sent messages", "itens enviados"]

with open(os.getenv("EMAIL_ACCOUNTS_FILE", "accounts.example.json"), "r", encoding="utf-8") as f:
    CONTAS = json.load(f)

def data_local_formatada(data_email):
    if not data_email:
        return ""
    try:
        data_email = data_email.astimezone()
    except Exception:
        pass
    return data_email.strftime("%d/%m/%Y %H:%M:%S")


def agrupar_por_cadeia(todas_mensagens):
    """Agrupa mensagens por conversa usando assunto e referencias do cabecalho."""
    if not todas_mensagens:
        return []

    pais = list(range(len(todas_mensagens)))

    def achar(i):
        while pais[i] != i:
            pais[i] = pais[pais[i]]
            i = pais[i]
        return i

    def unir(a, b):
        ra = achar(a)
        rb = achar(b)
        if ra != rb:
            pais[rb] = ra

    por_assunto = {}
    por_msg_id = {}

    for i, msg in enumerate(todas_mensagens):
        chave_assunto = (msg["usuario"].lower(), msg["assunto_base"])
        if chave_assunto in por_assunto:
            unir(i, por_assunto[chave_assunto])
        else:
            por_assunto[chave_assunto] = i

        if msg["msg_id"]:
            por_msg_id[msg["msg_id"]] = i

    for i, msg in enumerate(todas_mensagens):
        for ref_id in msg.get("referencias_ids", []):
            j = por_msg_id.get(ref_id)
            if j is not None and todas_mensagens[j]["usuario"].lower() == msg["usuario"].lower():
                unir(i, j)

    grupos = defaultdict(list)
    for i, msg in enumerate(todas_mensagens):
        grupos[achar(i)].append(msg)

    return list(grupos.values())

def calcular_tempo_resposta(mensagens_ordenadas, usuario_email):
    """
    Calcula:
    - tempo de resposta do destinatário (quem recebeu o e-mail da conta monitorada)
    - tempo de resposta do remetente original (a própria conta, ao responder)
    Retorna: (resp_destinatario_seg, resp_conta_seg)
    """
    usuario_lower = usuario_email.lower()
    resp_destinatario = None
    resp_conta = None

    for i in range(1, len(mensagens_ordenadas)):
        anterior = mensagens_ordenadas[i - 1]
        atual    = mensagens_ordenadas[i]
        delta    = (atual["data_envio"] - anterior["data_envio"]).total_seconds()
        if delta < 0:
            continue

        rem_atual = atual["remetente_email"]
        rem_ant   = anterior["remetente_email"]

        # O destinatário respondeu (a conta monitorada enviou antes, e outra pessoa respondeu)
        if rem_ant == usuario_lower and rem_atual != usuario_lower:
            if resp_destinatario is None:
                resp_destinatario = delta

        # A conta monitorada respondeu (outra pessoa enviou antes)
        if rem_ant != usuario_lower and rem_atual == usuario_lower:
            if resp_conta is None:
                resp_conta = delta

    return resp_destinatario, resp_conta

def tempo_formatado(segundos):
    """Converte segundos em texto legível: '2 dias 3h 15min'."""
    if segundos < 0:
        segundos = 0
    dias    = int(segundos // 86400)
    horas   = int((segundos % 86400) // 3600)
    minutos = int((segundos % 3600) // 60)
    partes = []
    if dias:
        partes.append(f"{dias} dia{'s' if dias > 1 else ''}")
    if horas:
        partes.append(f"{horas}h")
    if minutos and not dias:
        partes.append(f"{minutos}min")
    return " ".join(partes) if partes else "< 1 min"

def listar_pastas_imap(conta):
    mail = imaplib.IMAP4_SSL(conta["servidor"], conta["porta"])
    try:
        mail.login(conta["usuario"], conta["senha"])
        status, lista_pastas = mail.list()
    finally:
        try:
            mail.logout()
        except Exception:
            pass

    if status != "OK":
        raise RuntimeError("Nao foi possivel listar as pastas do e-mail.")

    pastas = []
    for entrada in lista_pastas:
        linha = entrada.decode(errors="replace")
        match = re.search(r'"([^"]+)"\s*$', linha)
        if match:
            pasta_imap = match.group(1)
        else:
            pasta_imap = linha.split()[-1].strip('"').strip()

        pasta_nome = decodificar_pasta_imap(pasta_imap)
        pasta_normalizada = normalizar_texto(pasta_nome)
        if any(p in pasta_normalizada for p in PASTAS_IGNORAR):
            continue

        pastas.append((pasta_imap, pasta_nome))

    return pastas

def decodificar_cabecalho(valor):
    if not valor:
        return ""
    partes = decode_header(valor)
    resultado = []
    for parte, enc in partes:
        if isinstance(parte, bytes):
            resultado.append(parte.decode(enc or "utf-8", errors="replace"))
        else:
            resultado.append(str(parte))
    return " ".join(resultado).strip()

def obter_remetente(msg):
    """Extrai nome + e-mail do campo From."""
    de = decodificar_cabecalho(msg.get("From", ""))
    match = re.search(r"<(.+?)>", de)
    if match:
        email_addr = match.group(1).strip()
        nome = de[:de.index("<")].strip().strip('"')
        return f"{nome} <{email_addr}>" if nome else email_addr
    return de.strip()

def normalizar_assunto(assunto):
    '''Remove RE:, FW:, Enc:, Res: para agrupar threads pelo assunto base.'''
    assunto = assunto.strip()
    padrao_prefixo = r"^(re|fw|fwd|enc|encaminhar|encaminhado|res|resp)[\s:]+"
    while True:
        assunto_limpo = re.sub(padrao_prefixo, "", assunto, flags=re.IGNORECASE).strip()
        if assunto_limpo == assunto:
            break
        assunto = assunto_limpo
    return assunto.strip().lower()

def extrair_email(campo):
    """Extrai apenas o endereço de e-mail de um campo From/To."""
    if not campo:
        return ""
    match = re.search(r"<(.+?)>", campo)
    if match:
        return match.group(1).strip().lower()
    return campo.strip().lower()

def obter_data(msg):
    """Retorna datetime com timezone do e-mail."""
    try:
        dt = parsedate_to_datetime(msg.get("Date", ""))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except Exception:
        return datetime.now(timezone.utc)
    
def ids_de_referencia(valor):
    """Extrai Message-IDs de campos In-Reply-To e References."""
    if not valor:
        return []
    return re.findall(r"<[^>]+>", valor)

def assunto_indica_resposta(assunto):
    """Identifica se o assunto original ja veio como resposta/encaminhamento."""
    return bool(re.match(
        r"^\s*(re|fw|fwd|enc|encaminhar|encaminhado|res|resp|Re|RES|RE|INDICAÇÃO DE CONDUTOR - AUTO)[\s:]+",
        assunto or "",
        flags=re.IGNORECASE,
    ))

def eh_pasta_enviados(nome):
    return any(p in nome.lower() for p in PASTAS_ENVIADOS)

def buscar_imap_controlado(conta, dias):
    corte = (datetime.now() - timedelta(days=dias)).strftime("%d-%b-%Y")
    pastas = listar_pastas_imap(conta)
    ids_vistos = set()
    lock = Lock()
    mensagens = []

    print(f"Pastas validas encontradas: {len(pastas)}")

    max_workers = max(1, min(MAX_CONEXOES_IMAP, len(pastas)))
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futuros = {
            executor.submit(
                buscar_pasta_em_lotes,
                conta,
                pasta_imap,
                corte,
                ids_vistos,
                lock,
                pasta_nome,
            ): pasta_nome
            for pasta_imap, pasta_nome in pastas
        }

        for futuro in as_completed(futuros):
            pasta = futuros[futuro]
            resultado = futuro.result()
            print(f"  {pasta}: {len(resultado)} e-mail(s)")
            mensagens.extend(resultado)

    return mensagens


def separar_lotes(lista, tamanho):
    for indice in range(0, len(lista), tamanho):
        yield lista[indice:indice + tamanho]


def buscar_pasta_em_lotes(conta, pasta_imap, corte, ids_vistos, lock, pasta_nome):
    mensagens = []
    mail = None

    try:
        mail = imaplib.IMAP4_SSL(conta["servidor"], conta["porta"], timeout=45)
        mail.login(conta["usuario"], conta["senha"])
        status, _ = mail.select(f'"{pasta_imap}"', readonly=True)
        if status != "OK":
            return mensagens

        status, dados = mail.search(None, f'(SINCE "{corte}")')
        if status != "OK" or not dados or not dados[0]:
            return mensagens

        uids = dados[0].split()
        for lote in separar_lotes(uids, TAMANHO_LOTE_FETCH):
            intervalo = b",".join(lote).decode()
            status_fetch, itens = mail.fetch(intervalo, "(BODY.PEEK[HEADER])")
            if status_fetch != "OK":
                continue

            for item in itens:
                if not isinstance(item, tuple) or not item[1]:
                    continue

                msg = parsear_mensagem(
                    item[1],
                    conta["nome"],
                    conta["usuario"],
                    pasta_nome,
                    "IMAP",
                )
                chave = msg["msg_id"] or f"{msg['remetente']}|{msg['assunto_raw']}|{msg['data_envio']}"
                with lock:
                    if chave in ids_vistos:
                        continue
                    ids_vistos.add(chave)
                mensagens.append(msg)

    except Exception as exc:
        print(f"  [!] Erro na pasta {pasta_nome}: {exc}")
    finally:
        if mail:
            try:
                mail.logout()
            except Exception:
                pass

    return mensagens

def decodificar_pasta_imap(nome):
    """Converte nomes de pasta IMAP em Modified UTF-7 para texto legivel."""
    resultado = []
    i = 0
    while i < len(nome):
        if nome[i] != "&":
            resultado.append(nome[i])
            i += 1
            continue

        fim = nome.find("-", i)
        if fim == -1:
            resultado.append(nome[i:])
            break

        trecho = nome[i + 1:fim]
        if trecho == "":
            resultado.append("&")
        else:
            dados = trecho.replace(",", "/")
            dados += "=" * (-len(dados) % 4)
            try:
                resultado.append(base64.b64decode(dados).decode("utf-16-be"))
            except Exception:
                resultado.append(nome[i:fim + 1])
        i = fim + 1

    return "".join(resultado)

def normalizar_texto(valor):
    valor = str(valor or "").lower()
    valor = unicodedata.normalize("NFKD", valor)
    return "".join(ch for ch in valor if not unicodedata.combining(ch))

def parsear_mensagem(raw_bytes, conta_nome, usuario, pasta="", protocolo=""):
    """Converte bytes brutos de e-mail em dicionário padronizado."""
    msg         = email.message_from_bytes(raw_bytes)
    assunto_raw = decodificar_cabecalho(msg.get("Subject", "(Sem assunto)"))
    remetente   = obter_remetente(msg)
    msg_id      = msg.get("Message-ID", "").strip()
    in_reply_to = msg.get("In-Reply-To", "").strip()
    references  = msg.get("References", "").strip()
    return {
        "conta":           conta_nome,
        "usuario":         usuario,
        "pasta":           pasta,
        "protocolo":       protocolo,
        "assunto_raw":     assunto_raw,
        "assunto_base":    normalizar_assunto(assunto_raw),
        "remetente":       remetente,
        "remetente_email": extrair_email(remetente),
        "destinatarios":   decodificar_cabecalho(msg.get("To", "")),
        "data_envio":      obter_data(msg),
        "msg_id":          msg_id,
        "in_reply_to":     in_reply_to,
        "references":      references,
        "referencias_ids": ids_de_referencia(in_reply_to) + ids_de_referencia(references),
        "assunto_resposta": assunto_indica_resposta(assunto_raw),
        "eh_enviado":      eh_pasta_enviados(pasta),
    }

def analisar_threads(todas_mensagens):
    resultados = []
    agora = datetime.now(timezone.utc)

    for mensagens in agrupar_por_cadeia(todas_mensagens):
        mensagens.sort(key=lambda m: m["data_envio"])

        primeira = mensagens[0]
        ultima   = mensagens[-1]
        total    = len(mensagens)

        REMETENTES_IGNORADOS = {
        "bpms@prodemge.gov.br"
        "mailer-daemon@empresa.com.br"
        }

        if (
            primeira["remetente_email"].lower() in REMETENTES_IGNORADOS
            or ultima["remetente_email"].lower() in REMETENTES_IGNORADOS
        ):
            continue

        usuario_email = primeira["usuario"].lower()
        remetentes_unicos = set(m["remetente_email"] for m in mensagens)
        ambos = total > 1 and len(remetentes_unicos) > 1

        pendente_seg = (agora - ultima["data_envio"]).total_seconds()

        # Tempo de resposta de cada parte
        resp_dest_seg, resp_conta_seg = calcular_tempo_resposta(mensagens, usuario_email)
        primeira_coletada_ja_e_resposta = bool(primeira["in_reply_to"] or primeira["references"] or primeira["assunto_resposta"])
        observacao_cadeia = (
            "Primeira mensagem coletada ja e resposta/encaminhamento"
            if primeira_coletada_ja_e_resposta
            else "Cadeia iniciada dentro do periodo analisado"
        )

        # Quem deve responder agora?
        if ultima["remetente_email"] == usuario_email or ultima["eh_enviado"]:
            aguardando_de = "Destinatário"
        else:
            aguardando_de = "Conta monitorada"

        if total == 1 and primeira_coletada_ja_e_resposta:
            status    = "↩️ Resposta isolada no período"
            cor_linha = "FCE5CD"   # laranja
        elif total == 1:
            status    = "⏳ Aguardando 1ª resposta"
            cor_linha = "FFF2CC"   # amarelo
        elif ambos:
            status    = "💬 Em andamento (ambos responderam)"
            cor_linha = "D9EAD3"   # verde
        else:
            status    = "⚠️ Apenas um lado respondeu"
            cor_linha = "FCE5CD"   # laranja

        resultados.append({
            "Conta":                  primeira["conta"],
            "Protocolo":              mensagens[0]["protocolo"],
            "Pasta":                  mensagens[0]["pasta"],
            "Usuário":                primeira["usuario"],
            "Assunto":                primeira["assunto_raw"],
            "Nº Msgs":                total,
            "From do 1º E-mail":      primeira["remetente"],
            "Último Remetente":       ultima["remetente"],
            "Observação da Cadeia":   observacao_cadeia,
            "Aguardando Resp. De":    aguardando_de,
            "1ª Mensagem":            primeira["data_envio"].strftime("%d/%m/%Y %H:%M"),
            "Última Mensagem":        ultima["data_envio"].strftime("%d/%m/%Y %H:%M"),
            "Data Último E-mail":     ultima["data_envio"].strftime("%d/%m/%Y %H:%M:%S"),
            "Minutos Pendente":       round(pendente_seg / 60),
            "Pendente Há":            tempo_formatado(pendente_seg),
            "Resp. Destinatário":     tempo_formatado(resp_dest_seg) if resp_dest_seg is not None else "—",
            "Resp. Conta Monitorada": tempo_formatado(resp_conta_seg) if resp_conta_seg is not None else "—",
            "Ambos Responderam":      "Sim" if ambos else "Não",
            "Status":                 status,
            "_cor":                   cor_linha,
            "_pendente_seg":          int(pendente_seg),
        })

    resultados.sort(key=lambda r: r["_pendente_seg"], reverse=True)
    return resultados


def coletar_emails(dias):
    contas = CONTAS  # sua lista local de contas

    if not contas:
        raise ValueError("Nenhuma conta configurada")

    mensagens = []

    for conta in contas:

        protocolo = conta.get("protocolo", "imap").lower()

        print(f"\nColetando {conta['usuario']} via {protocolo.upper()}...")

        try:
            if protocolo == "imap":
                msgs = buscar_imap_controlado(conta, dias)
            else:
                print(f"Protocolo não suportado: {protocolo}")
                continue

            # identifica de qual caixa veio o e-mail
            for msg in msgs:
                msg["caixa_monitorada"] = conta["usuario"]

            mensagens.extend(msgs)

        except Exception as e:
            print(f"Erro na conta {conta['usuario']}: {e}")

    mensagens.sort(
        key=lambda item: item["data_envio"],
        reverse=True
    )

    return mensagens


def montar_linhas(mensagens):
    data_pesquisa = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    linhas = []

    for msg in mensagens:
        linhas.append({
            "NOME DO ARQUIVO": msg.get("assunto_raw", ""),
            "REMETENTE": msg.get("remetente", ""),
            "PASTA": msg.get("pasta", ""),
            "DATA E HORA DO EMAIL": data_local_formatada(msg.get("data_envio")),
            "DATA DA PESQUISA": data_pesquisa,
        })

    return linhas


def ajustar_colunas(ws):
    for coluna in range(1, ws.max_column + 1):
        letra = get_column_letter(coluna)
        largura = 14
        for cell in ws[letra]:
            largura = max(largura, len(str(cell.value or "")) + 2)
        ws.column_dimensions[letra].width = min(largura, 55)


def aplicar_estilo(ws):
    azul = "1F4E79"
    cabecalho_fill = PatternFill("solid", fgColor=azul)
    borda = Border(
        left=Side(style="thin", color="D9E2F3"),
        right=Side(style="thin", color="D9E2F3"),
        top=Side(style="thin", color="D9E2F3"),
        bottom=Side(style="thin", color="D9E2F3"),
    )

    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = cabecalho_fill
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = borda

    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.border = borda
            cell.alignment = Alignment(vertical="center", wrap_text=True)

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:{get_column_letter(ws.max_column)}{ws.max_row}"
    ajustar_colunas(ws)


def criar_resumo(wb, linhas):
    ws = wb.create_sheet("Resumo")

    ws.append([])
    ws.append(["Conta", "Pendências"])

    usuarios = {}

    for linha in linhas:
        usuario = linha["USUÁRIO"]
        usuarios[usuario] = usuarios.get(usuario, 0) + 1

    for usuario, quantidade in sorted(
        usuarios.items(),
        key=lambda x: x[1],
        reverse=True
    ):
        ws.append([usuario, quantidade])

def exportar_excel(linhas, caminho_final):
    wb = openpyxl.Workbook()

    colunas = [
        "ASSUNTO",
        "ÚLTIMO REMETENTE",
        "DATA ÚLTIMO EMAIL",
        "MINUTOS PENDENTE",
        "TEMPO PENDENTE",
        "USUÁRIO",
        "PASTA",
        "DATA DA PESQUISA",
    ]

    # --------------------------------------------------
    # CASO NÃO EXISTAM DADOS
    # --------------------------------------------------
    if not linhas:
        ws = wb.active
        ws.title = "Sem Dados"

        ws.append(["Mensagem"])
        ws.append(
            ["Nenhuma pendência encontrada para os filtros aplicados."]
        )

        aplicar_estilo(ws)

        try:
            wb.save(caminho_final)
        except PermissionError:
            print(
                f"\nERRO: Não foi possível salvar '{caminho_final}'. "
                "Verifique se a planilha está aberta."
            )
            raise

        return

    # Remove a aba padrão apenas quando houver dados
    wb.remove(wb.active)

    # --------------------------------------------------
    # AGRUPA POR USUÁRIO
    # --------------------------------------------------
    usuarios = {}

    for linha in linhas:
        usuario = linha["USUÁRIO"]

        if usuario not in usuarios:
            usuarios[usuario] = []

        usuarios[usuario].append(linha)

    # --------------------------------------------------
    # CRIA ABAS
    # --------------------------------------------------
    for usuario, dados in usuarios.items():

        nome_aba = usuario.split("@")[0][:31]

        ws = wb.create_sheet(title=nome_aba)

        ws.append(colunas)

        dados.sort(
            key=lambda x: x["MINUTOS PENDENTE"],
            reverse=True
        )

        for linha in dados:
            ws.append([
                linha["ASSUNTO"],
                linha["ÚLTIMO REMETENTE"],
                linha["DATA ÚLTIMO EMAIL"],
                linha["MINUTOS PENDENTE"],
                linha["TEMPO PENDENTE"],
                linha["USUÁRIO"],
                linha["PASTA"],
                linha["DATA DA PESQUISA"],
            ])

        aplicar_estilo(ws)

    # --------------------------------------------------
    # GARANTIA DE SEGURANÇA
    # --------------------------------------------------
    if len(wb.worksheets) == 0:
        ws = wb.create_sheet("Sem Dados")
        ws["A1"] = "Nenhum registro encontrado."

    # Garantir pelo menos uma aba visível
    visiveis = [
        ws for ws in wb.worksheets
        if ws.sheet_state == "visible"
    ]

    if not visiveis:
        wb.worksheets[0].sheet_state = "visible"

    # --------------------------------------------------
    # SALVAR
    # --------------------------------------------------
    try:
        wb.save(caminho_final)

    except PermissionError:
        print(
            f"\nERRO: Não foi possível salvar '{caminho_final}'. "
            "Verifique se a planilha está aberta."
        )
        raise

    except Exception as e:
        print(f"\nERRO AO SALVAR PLANILHA: {e}")

        print("Abas existentes:")

        for ws in wb.worksheets:
            print(
                f" - {ws.title} "
                f"(state={ws.sheet_state})"
            )

        raise

def main():
    parser = argparse.ArgumentParser(
        description="Coleta e-mails via IMAP e gera a planilha quantitativa de seminovos."
    )
    parser.add_argument("--dias", type=int, default=30, help="Quantidade de dias retroativos para buscar.")
    parser.add_argument("--saida", default=caminho_final, help="Arquivo Excel de retorno.")
    args = parser.parse_args()

    print("=" * 60)
    print("  ROBO QUANTITATIVO DE E-MAILS - SEMINOVOS")
    print(f"  Periodo: ultimos {args.dias} dias")
    print("=" * 60)

    mensagens = coletar_emails(args.dias)

    # Analisa as threads coletadas
    threads = analisar_threads(mensagens)

    # Mantém apenas pendências da Dukar até 2 horas
    threads = [
        t for t in threads
        if t["Aguardando Resp. De"] == "Conta monitorada"
        and t["_pendente_seg"] <= 7200
    ]

    # Ignora BPMS / Governo de Minas
    threads = [
        t for t in threads
        if "prodemge.gov.br" not in str(t).lower()
    ]

    linhas = []
    data_pesquisa = datetime.now().strftime("%d/%m/%Y %H:%M:%S")

    for t in threads:
        linhas.append({
            "ASSUNTO": t["Assunto"],
            "ÚLTIMO REMETENTE": t["Último Remetente"],
            "DATA ÚLTIMO EMAIL": t["Última Mensagem"],
            "MINUTOS PENDENTE": round(t["_pendente_seg"] / 60),
            "TEMPO PENDENTE": t["Pendente Há"],
            "USUÁRIO": t["Usuário"],
            "PASTA": t["Pasta"],
            "DATA DA PESQUISA": data_pesquisa,
        })

    print("\nDEBUG")
    print(f"Mensagens coletadas : {len(mensagens)}")
    print(f"Threads encontradas : {len(threads)}")
    print(f"Linhas exportadas   : {len(linhas)}")

    exportar_excel(linhas, args.saida)

    print("\nRESUMO")
    print("-" * 45)
    print(f"E-mails coletados : {len(linhas)}")
    print(f"Arquivo gerado    : {Path(args.saida).resolve()}")


if __name__ == "__main__":
    main()

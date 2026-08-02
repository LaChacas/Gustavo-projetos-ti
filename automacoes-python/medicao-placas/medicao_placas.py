from seleniumbase import SB
import time
import os
from tkinter import filedialog
from openpyxl import load_workbook


URL_LOGIN = os.getenv("MEDICAO_URL_LOGIN", "https://sistema.exemplo.com/login.aspx")
URL_MEDICAO = os.getenv("MEDICAO_URL_MEDICAO", "https://sistema.exemplo.com/wbpMedicaoServicoPendente.aspx")
MEDICAO_USERNAME = os.getenv("MEDICAO_USERNAME", "")
MEDICAO_PASSWORD = os.getenv("MEDICAO_PASSWORD", "")
CLIENTE_NOME = os.getenv("MEDICAO_CLIENTE_NOME", "CLIENTE EXEMPLO")

CAMPO_PLACA = '//input[@id="vFINDPLACA"]'
CLIENTE = f'//span[contains(text(), "{CLIENTE_NOME}")]'
CLIENTE_RESERVA = '//span[contains(text(), "CLIENTE")]'
RESULTADO_PLACA = '//span[@id="span_vG3PROCESSOTRIBUTOVEICULOPLACA_0001"]'
CHECKBOX_TODOS = '//input[@name="selectAllCheckboxGridTributo"]'
BOTAO_ADICIONAR_DESPESAS = '//input[@name="BTNBTNADICIONARDESPESAS"]'
BOTAO_GERAR_MEDICAO = '//input[contains(@value, "Gerar Medi")]'
BOTAO_CONFIRMAR = '//input[@value="Confirmar"]'


def escolher_arquivo():
    caminhoPlanilha = filedialog.askopenfilename(
        title="Escolha um arquivo",
        filetypes=[("Todos os arquivos", "*.*"), ("Arquivos de texto", "*.txt")]
    )
    return caminhoPlanilha


def abrir_medicao(sb):
    sb.open(URL_MEDICAO)
    sb.wait_for_ready_state_complete(timeout=30)
    selecionar_cliente_movida(sb)


def selecionar_cliente_movida(sb):
    sb.wait_for_ready_state_complete(timeout=90)

    if sb.is_element_visible(CAMPO_PLACA):
        return

    for tentativa in range(1, 5):
        try:
            sb.click(CLIENTE, timeout=30)
        except:
            sb.click(CLIENTE_RESERVA, timeout=20)

        time.sleep(2)

        try:
            sb.click(CLIENTE, timeout=20)
        except:
            sb.click(CLIENTE_RESERVA, timeout=20)

        time.sleep(5)

        if sb.is_element_visible(CAMPO_PLACA):
            return

        print(f"Tentativa {tentativa}: cliente selecionado, mas campo da placa ainda nao abriu.")

    sb.wait_for_element_visible(CAMPO_PLACA, timeout=60)


def esperar_voltar_para_medicao(sb):
    selecionar_cliente_movida(sb)


def confirmar_apareceu(sb):
    return sb.is_element_present(BOTAO_CONFIRMAR) or sb.is_element_clickable(BOTAO_CONFIRMAR)


def esperar_confirmar_aparecer(sb, timeout=90):
    inicio = time.time()

    while time.time() - inicio < timeout:
        sb.wait_for_ready_state_complete(timeout=30)

        if confirmar_apareceu(sb):
            return True

        time.sleep(3)

    return False


def clicar_gerar_medicao(sb):
    for tentativa in range(1, 4):
        sb.wait_for_ready_state_complete(timeout=30)

        try:
            sb.scroll_to(BOTAO_GERAR_MEDICAO)
            time.sleep(1)
            sb.click(BOTAO_GERAR_MEDICAO, timeout=10)
        except:
            pass

        if esperar_confirmar_aparecer(sb, timeout=90):
            return

        clicou = sb.execute_script("""
            const botoes = [...document.querySelectorAll('input, button')];
            const gerarMedicao = botoes.find((botao) => {
                const texto = botao.value || botao.innerText || '';
                const visivel = botao.offsetParent !== null;

                return visivel && texto.includes('Gerar Medi');
            });

            if (!gerarMedicao) {
                return false;
            }

            gerarMedicao.scrollIntoView({block: 'center'});
            gerarMedicao.click();
            return true;
        """)

        if esperar_confirmar_aparecer(sb, timeout=90):
            return

        print(f"Tentativa {tentativa}: clique em Gerar Medição não abriu a confirmação. Clicou: {clicou}")

    raise Exception("Gerar Medição foi encontrado, mas não abriu a tela do botão Confirmar.")


def gerar_e_confirmar_medicao(sb):
    clicar_gerar_medicao(sb)
    sb.wait_for_ready_state_complete(timeout=30)

    sb.wait_for_element_clickable(BOTAO_CONFIRMAR, timeout=90)
    sb.click(BOTAO_CONFIRMAR)

    esperar_voltar_para_medicao(sb)


def marcar_placas_como_ok(planilha, placas_processadas):
    for item in placas_processadas:
        planilha.cell(row=item["linha"], column=2, value="Ok!")


def resultado_placa_apareceu(sb, timeout=20):
    inicio = time.time()

    while time.time() - inicio < timeout:
        if sb.is_element_visible(RESULTADO_PLACA):
            return True

        time.sleep(1)

    return False


caminhoPlanilha = escolher_arquivo()

if not caminhoPlanilha:
    print("Nenhum arquivo selecionado.")
    raise SystemExit

arquivo_excel = load_workbook(caminhoPlanilha)
planilha = arquivo_excel["Planilha1"]

placas_processadas = []

with SB() as sb:
    """URL alternativa de producao pode ser configurada por variavel de ambiente."""
    sb.open(URL_LOGIN)
    sb.maximize_window()

    try:
        sb.click('//input[@name="BTNLOGIN"]', timeout=5)
    except:
        print()

    if not MEDICAO_USERNAME or not MEDICAO_PASSWORD:
        raise RuntimeError("Configure MEDICAO_USERNAME e MEDICAO_PASSWORD antes de executar.")

    sb.type('//input[@id="vUSERNAME"]', MEDICAO_USERNAME)
    sb.type('//input[@id="vUSERPASSWORD"]', MEDICAO_PASSWORD)
    sb.click('//input[@name="BTNENTER"]')
    time.sleep(1)

    abrir_medicao(sb)

    for linha in planilha.iter_rows(min_row=2, max_row=planilha.max_row):
        status = linha[1].value

        if status and str(status).strip():
            continue

        placa = linha[0].value

        if not placa or not str(placa).strip():
            continue

        placa = str(placa).strip()

        sb.wait_for_element_visible(CAMPO_PLACA, timeout=30)
        sb.clear(CAMPO_PLACA)
        sb.type(CAMPO_PLACA, placa)
        time.sleep(3)

        try:
            if not resultado_placa_apareceu(sb, timeout=20):
                raise Exception("Resultado da placa não apareceu dentro do tempo esperado.")

            sb.click(CHECKBOX_TODOS)
            sb.click(BOTAO_ADICIONAR_DESPESAS)
            placas_processadas.append({
                "placa": placa,
                "linha": linha[0].row,
                "status": "processado"
            })

        except:
            planilha.cell(row=linha[0].row, column=2, value="Placa não encontrada!")
            arquivo_excel.save(caminhoPlanilha)
            continue

        if len(placas_processadas) == 50:
            gerar_e_confirmar_medicao(sb)

            marcar_placas_como_ok(planilha, placas_processadas)
            arquivo_excel.save(caminhoPlanilha)

            placas_processadas = []

    if placas_processadas:
        gerar_e_confirmar_medicao(sb)

        marcar_placas_como_ok(planilha, placas_processadas)
        arquivo_excel.save(caminhoPlanilha)

print("Processo finalizado.")

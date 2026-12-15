import os
import re
import logging
from datetime import datetime
import requests
from dotenv import load_dotenv

# Força o .env a sobrescrever qualquer variável antiga do Windows
load_dotenv(override=True)

raw_token = os.getenv("CLOUDFLARE_API_TOKEN", "")
API_TOKEN = re.sub(r"[^a-zA-Z0-9_-]", "", raw_token)
NOME_DA_LISTA = os.getenv("NOME_DA_LISTA", "ips_bloqueados").strip()
NOME_DA_REGRA = os.getenv("NOME_DA_REGRA", "Bloqueio Global - Lista de IPs").strip()
MODO_TESTE = os.getenv("MODO_TESTE", "True").strip().lower() in ("true", "1", "sim", "yes")

BASE_URL = "https://api.cloudflare.com/client/v4"
HEADERS = {
    "Authorization": f"Bearer {API_TOKEN}",
    "Content-Type": "application/json"
}

def configurar_logger():
    os.makedirs("logs", exist_ok=True)
    modo_str = "simulacao" if MODO_TESTE else "producao"
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    arquivo_log = os.path.join("logs", f"{modo_str}_{timestamp}.log")

    logger = logging.getLogger("CloudflareWAF")
    logger.setLevel(logging.INFO)
    formato = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s", datefmt="%Y-%m-%d %H:%M:%S")

    file_handler = logging.FileHandler(arquivo_log, encoding="utf-8")
    file_handler.setFormatter(formato)
    logger.addHandler(file_handler)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formato)
    logger.addHandler(console_handler)

    return logger, arquivo_log

def listar_todas_zonas(logger):
    zonas = []
    pagina = 1
    while True:
        resp = requests.get(
            f"{BASE_URL}/zones",
            headers=HEADERS,
            params={"page": pagina, "per_page": 50}
        ).json()

        if not resp.get("success"):
            logger.error(f"Erro ao listar zonas: {resp.get('errors')}")
            break

        zonas.extend(resp["result"])
        info = resp.get("result_info", {})
        if pagina >= info.get("total_pages", 1):
            break
        pagina += 1
    return zonas

def processar_zona(zone_id, zone_name, logger):
    url_entrypoint = f"{BASE_URL}/zones/{zone_id}/rulesets/phases/http_request_firewall_custom/entrypoint"
    expressao_nova = f"(ip.src in ${NOME_DA_LISTA})"
    padrao_lista = re.compile(rf"\${re.escape(NOME_DA_LISTA)}\b")

    resp_get = requests.get(url_entrypoint, headers=HEADERS).json()
    regras_existentes = []
    ruleset_id = None

    if resp_get.get("success"):
        resultado = resp_get["result"]
        ruleset_id = resultado.get("id")
        regras_existentes = resultado.get("rules", [])

        for r in regras_existentes:
            expressao_atual = r.get("expression", "")
            nome_atual = r.get("description", "Sem nome")
            rule_id = r.get("id")

            if padrao_lista.search(expressao_atual):
                if nome_atual == NOME_DA_REGRA:
                    logger.info(f"[OK] {zone_name}: Regra já existe com o nome padrão.")
                else:
                    if MODO_TESTE:
                        logger.info(f"[SIMULAÇÃO - RENOMEAR] {zone_name}: '{nome_atual}' -> '{NOME_DA_REGRA}'.")
                    else:
                        url_update = f"{BASE_URL}/zones/{zone_id}/rulesets/{ruleset_id}/rules/{rule_id}"
                        payload_update = {
                            "description": NOME_DA_REGRA,
                            "expression": expressao_atual,
                            "action": r.get("action", "block"),
                            "enabled": r.get("enabled", True)
                        }
                        resp_patch = requests.patch(url_update, headers=HEADERS, json=payload_update).json()

                        if resp_patch.get("success"):
                            logger.info(f"[RENOMEADO] {zone_name}: '{nome_atual}' -> '{NOME_DA_REGRA}'.")
                        else:
                            logger.error(f"[FALHA AO RENOMEAR] {zone_name}: {resp_patch.get('errors')}")
                return

    if len(regras_existentes) >= 5:
        logger.warning(f"[LIMITE ATINGIDO] {zone_name}: Já possui 5 regras no plano gratuito.")
        return

    if MODO_TESTE:
        logger.info(f"[SIMULAÇÃO - CRIAR] {zone_name}: Receberia a regra '{NOME_DA_REGRA}'.")
        return

    # Monta a lista preservando as regras existentes e adicionando a nova no final
    regras_atualizadas = []
    for r in regras_existentes:
        regras_atualizadas.append({
            "id": r["id"],
            "description": r.get("description", ""),
            "expression": r["expression"],
            "action": r["action"],
            "enabled": r.get("enabled", True)
        })

    regras_atualizadas.append({
        "description": NOME_DA_REGRA,
        "expression": expressao_nova,
        "action": "block",
        "enabled": True
    })

    # Usa PUT no entrypoint (cria o ruleset se não existir ou atualiza se já existir)
    resp_put = requests.put(
        url_entrypoint,
        headers=HEADERS,
        json={"rules": regras_atualizadas}
    ).json()

    if resp_put.get("success"):
        logger.info(f"[CRIADO] {zone_name}: Regra aplicada com sucesso!")
    else:
        logger.error(f"[FALHA AO CRIAR] {zone_name}: {resp_put.get('errors')}")

if __name__ == "__main__":
    if not API_TOKEN:
        print("ERRO CRÍTICO: A variável CLOUDFLARE_API_TOKEN não foi encontrada no arquivo .env.")
        exit(1)

    logger, caminho_log = configurar_logger()

    if MODO_TESTE:
        logger.info("=== INICIANDO EM MODO DE SIMULAÇÃO (DRY-RUN) ===")
    else:
        logger.info("=== INICIANDO EM MODO DE PRODUÇÃO ===")

    zonas = listar_todas_zonas(logger)
    logger.info(f"Total de domínios encontrados: {len(zonas)}")

    for z in zonas:
        processar_zona(z["id"], z["name"], logger)

    logger.info(f"=== EXECUÇÃO FINALIZADA | Log salvo em: {caminho_log} ===")
# Automação de Bloqueio Global de IPs (Cloudflare WAF)

Script em Python para aplicar e padronizar automaticamente uma regra de firewall (**Regra Personalizada / Custom Rule**) em todos os domínios de uma conta gratuita da Cloudflare, apontando para uma lista global de IPs (`ip.src in $nome_da_lista`).

## Funcionalidades

- **Varredura completa:** Percorre todos os domínios vinculados ao token (com suporte à paginação da API).
- **Verificação inteligente:** Detecta se o domínio já possui alguma regra referenciando a lista global, independentemente do nome da regra.
- **Padronização:** Renomeia regras antigas que já utilizam a lista para o nome padrão definido, preservando a expressão original e o status.
- **Respeito ao limite do plano Gratuito:** Verifica se o domínio já atingiu o limite de 5 regras personalizadas antes de tentar criar uma nova.
- **Modo de Simulação (Dry-Run):** Permite testar e auditar o que será alterado antes de aplicar mudanças em produção.
- **Logs auditáveis:** Gera arquivos de log com data e hora separados entre `simulacao_` e `producao_` na pasta `logs/`.

---

## Pré-requisitos na Cloudflare

1. **Lista Global de IPs:**
   - No menu lateral da conta, acesse **Gerenciar conta** > **Configurações** > **Listas**.
   - Crie ou localize sua lista de IPs e anote o **Nome da lista** técnico (ex: `ips_bloqueados`).
2. **Token de API:**
   - No canto superior direito, clique no ícone do seu perfil e acesse **Meu perfil** > **Tokens de API** > **Criar token** (escolha a opção **Criar token personalizado**).
   - Em **Permissões**, adicione as três linhas abaixo:
     - `Conta` | `Listas de filtros da conta` | `Leitura`
     - `Zona` | `Zona` | `Leitura`
     - `Zona` | `WAF da zona` | `Editar`
   - Em **Recursos da zona**, deixe selecionado **Incluir** > **Todas as zonas**.

---

## Instalação e Configuração (com `venv`)

1. **Clone o repositório e acesse a pasta do projeto:**
   ```bash
   git clone https://github.com/eulergui/cloudflare-add-list-to-rule.git
   cd cloudflare-add-list-to-rule
   ```

2. **Crie o ambiente virtual Python:**
   ```bash
   python -m venv venv
   ```

3. **Ative o ambiente virtual:**
   - **Windows (PowerShell):**
     ```powershell
     .\venv\Scripts\Activate.ps1
     ```
   - **Windows (CMD):**
     ```cmd
     venv\Scripts\activate.bat
     ```
   - **Linux / macOS:**
     ```bash
     source venv/bin/activate
     ```

4. **Instale as dependências:**
   ```bash
   pip install -r requirements.txt
   ```

5. **Configure as variáveis de ambiente:**
   Copie o arquivo de exemplo e preencha com seus dados:
   - **Windows (PowerShell/CMD):**
     ```powershell
     copy .env.example .env
     ```
   - **Linux / macOS:**
     ```bash
     cp .env.example .env
     ```
   Edite o arquivo `.env` inserindo seu `CLOUDFLARE_API_TOKEN` e o `NOME_DA_LISTA`.

---

## Como Executar

1. **Primeiro, rode em modo de simulação:**
   Certifique-se de que `MODO_TESTE=True` no arquivo `.env` e execute:
   ```bash
   python aplicar_bloqueio_waf.py
   ```
   Verifique a saída no terminal ou o arquivo gerado em `logs/simulacao_AAAA-MM-DD_HH-MM-SS.log`.

2. **Aplique em produção:**
   Altere `MODO_TESTE=False` no arquivo `.env` e execute novamente:
   ```bash
   python aplicar_bloqueio_waf.py
   ```

3. **Desativar o ambiente virtual após o uso:**
   ```bash
   deactivate
   ```

---

## Estrutura do Projeto

```text
cloudflare-add-list-to-rule/
├── logs/                      # Logs das execuções (ignorado pelo Git)
├── venv/                      # Ambiente virtual isolado (ignorado pelo Git)
├── .env                       # Credenciais e configurações reais (ignorado pelo Git)
├── .env.example               # Modelo de configuração
├── .gitignore                 # Regras de exclusão do Git
├── aplicar_bloqueio_waf.py    # Script principal
├── LICENSE                    # Licença MIT
├── README.md                  # Documentação do projeto
└── requirements.txt           # Dependências Python
```

---

## Transparência

Este projeto foi desenvolvido com o auxílio de Inteligência Artificial, tendo seu código revisado, testado e validado em ambiente de produção.

---

## Licença

Este projeto está licenciado sob a **Licença MIT** — consulte o arquivo [LICENSE](LICENSE) para mais detalhes. Você pode usar, copiar, modificar e distribuir o código livremente, desde que mantenha os avisos de direitos autorais originais.

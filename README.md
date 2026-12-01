# AgroClima — Backend Python (API analítica)

API em **FastAPI** que entrega os indicadores do AgroClima: temperatura e umidade (ThingSpeak), dashboards, qualidade dos dados, comparações e, para a exportação de uvas, **graus-dia, risco de míldio/oídio, janela de colheita, alertas e previsão**.

O Python **não acessa o banco nem o ThingSpeak**. Quem faz isso é a **API Java**, que também valida login e permissões. O Python busca os dados nela, calcula as análises e devolve para o frontend.

```
Frontend (Vite, :5173)  ──►  API Python (:8000)  ──►  API Java (:8080)  ──►  MySQL / ThingSpeak
```

## Sumário

[Requisitos](#requisitos) · [Como rodar](#como-rodar) · [Sistema completo](#rodando-o-sistema-completo) · [Endpoints](#endpoints) · [Indicadores de exportação](#indicadores-de-exportação) · [Alertas e previsão](#alertas-e-previsão) · [Configuração](#configuração-env) · [Confiabilidade](#confiabilidade-e-logs) · [Testes](#testes-e-qualidade) · [Docker](#docker) · [Deploy na nuvem](#deploy-na-nuvem) · [Estrutura](#estrutura)

## Requisitos

- Python 3.11 ou mais novo
- API Java rodando na porta 8080 (com o MySQL e o banco `agroclima`)

## Como rodar

Entre na pasta que contém o `requirements.txt` e execute:

**1. Crie o `.env`**

```powershell
Copy-Item .env.example .env
```

No CMD, use `copy .env.example .env`.

Preencha o `INTERNAL_API_KEY` com o **mesmo valor** do `.env` da API Java (mínimo 32 caracteres). Para gerar um:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

**2. Instale as dependências**

```powershell
pip install -r requirements-dev.txt
```

**3. Suba a API**

```powershell
python -m uvicorn app.main:app --reload --port 8000
```

Use `python -m ...` em vez do comando solto: no Windows, o `uvicorn` (e o `ruff`, `mypy`) podem não estar no PATH.

**4. Confira se está funcionando**

| O quê | Como |
|---|---|
| Documentação (Swagger) | http://localhost:8000/docs |
| API de pé | `curl.exe -i http://localhost:8000/health` |
| Pronta de verdade | `curl.exe -i http://localhost:8000/ready` |

O `/ready` deve responder `200` com `"status":"READY"`. Se responder `503`, veja o campo `checks`: `javaApi: false` indica API Java fora do ar, e `internalKey: false` indica chave interna ausente ou com menos de 32 caracteres.

## Rodando o sistema completo

Suba as três partes, cada uma em um terminal:

1. **API Java** na porta 8080, com o MySQL rodando e o banco criado: `CREATE DATABASE IF NOT EXISTS agroclima CHARACTER SET utf8mb4;`
2. **API Python** (passos acima) na porta 8000.
3. **Frontend**, na pasta dele:
   ```powershell
   copy .env.example .env
   npm install
   npm run dev
   ```
   Depois, abra http://localhost:5173.

## Endpoints

Todas as rotas `/api/v1/*` exigem `Authorization: Bearer <token>`. O token é validado na API Java.

| Método | Rota | Quem acessa |
|---|---|---|
| GET | `/api/v1/climate/current` | Qualquer usuário logado (últimas 24 h) |
| GET | `/api/v1/climate/history` | Qualquer usuário logado (`start`, `end`, `resolution`) |
| GET | `/api/v1/dashboard/summary` | Qualquer usuário logado |
| GET | `/api/v1/dashboard/producer` | Produtor/Admin (**obsoleta**, use `/summary`) |
| GET | `/api/v1/dashboard/analyst` | Analista/Admin |
| GET | `/api/v1/dashboard/quality` | Analista/Admin |
| GET | `/api/v1/dashboard/comparison` | Analista/Admin |
| GET | `/api/v1/dashboard/market` | Qualquer usuário logado |
| GET | `/api/v1/dashboard/forecast` | Qualquer usuário logado (projeção: ML ativo, senão estatística) |
| GET | `/api/v1/dashboard/alerts` | Qualquer usuário logado (`days`, `window`, `z_threshold`) |
| GET | `/api/v1/models/status` | `analytics.view` (status do modelo ativo e do histórico) |
| POST | `/api/v1/models/train` | `models.manage` (treina Random Forest / Gradient Boosting) |
| GET | `/api/v1/models/forecast` | `analytics.view` (`horizon` 1 a 7 dias) |
| DELETE | `/api/v1/models/active` | `models.manage` (remove o modelo ativo) |
| GET | `/api/v1/agronomy/plantations` | `plantations.manage` ou `plantations.read.all` |
| GET | `/api/v1/indicators/export` | Qualquer usuário logado (`start`, `end`, `base_temp`, `upper_temp`, `target_gdd`) |
| GET | `/api/v1/integrations/thingspeak/status` | Admin |
| POST | `/api/v1/integrations/thingspeak/sync` | Admin (`from` e `to` opcionais) |
| GET | `/health` | Público (liveness) |
| GET | `/ready` | Público (readiness) |

**Resolução do histórico** (`resolution`): `auto` usa leituras brutas até 48 h, por hora até 31 dias e por dia acima disso. `raw` é recusado se o período passar do limite de pontos. Os valores `hour` e `day` agregam a série. As métricas (média, mínimo, máximo) sempre usam as leituras brutas.

## Indicadores de exportação

`GET /api/v1/indicators/export` calcula, a partir de temperatura e umidade, o que o produtor precisa para planejar a exportação:

- **Graus-dia (GDD)**: por dia, `(Tmin + Tmax) / 2 - base`, com Tmin e Tmax limitados entre `base_temp` (padrão 10 °C) e `upper_temp` (padrão 35 °C). O acumulado soma só os dias completos.
- **Risco de doença** (por dia): horas favoráveis ao **míldio** (15 a 30 °C com umidade ≥ 90%) e ao **oídio** (20 a 27 °C com umidade ≥ 60%). O risco é `LOW` (< 4 h), `MODERATE` (4 a 7 h) ou `HIGH` (≥ 8 h).
- **Janela de colheita**: com o ritmo dos últimos 7 dias completos, projeta quando o acumulado chega a `target_gdd` (padrão 1500). Devolve a data mais cedo, a esperada e a mais tarde (P75, média e P25 do ritmo diário), além de quantos dos últimos dias tiveram risco alto de doença. O `status` é `REACHED`, `PROJECTED`, `BEYOND_HORIZON` (> 120 dias) ou `INSUFFICIENT_DATA` (< 3 dias recentes).

Parâmetros:

| Parâmetro | Padrão | Observação |
|---|---|---|
| `start`, `end` | últimos 30 dias | ISO 8601 com fuso. Use a **data da poda** em `start` para somar o ciclo certo. Informe os dois ou nenhum |
| `base_temp` | `10` | 0 a 20 °C |
| `upper_temp` | `35` | 20 a 50 °C; precisa ser maior que `base_temp` |
| `target_gdd` | `1500` | Valor de referência: **calibre por variedade** |

Exemplo:

```powershell
curl.exe -H "Authorization: Bearer <token>" "http://localhost:8000/api/v1/indicators/export?start=2026-09-01T00:00:00-03:00&end=2026-10-21T00:00:00-03:00&target_gdd=1400"
```

Campos principais da resposta: `gddAccumulated`, `completeDays`, `incompleteDays`, `currentDownyMildewRisk`, `currentPowderyMildewRisk`, `harvestWindow` e `days[]` (um item por dia, com GDD, acumulado e riscos). A lista `assumptions` descreve as regras usadas.

## Alertas e previsão

`GET /api/v1/dashboard/alerts?days=7&window=7&z_threshold=2` avalia os últimos `days` dias (1 a 60):

| Alerta | Regra | Severidade |
|---|---|---|
| `FROST` (geada) | temperatura mínima do dia ≤ 3 °C | `WARNING`; `CRITICAL` se ≤ 0 °C |
| `WATER_STRESS` | ≥ 4 h com DPV acima de 3 kPa | `WARNING`; `CRITICAL` com DPV acima de 4 kPa |
| `TEMPERATURE_ANOMALY` / `HUMIDITY_ANOMALY` | z-score da média diária contra os 14 dias completos anteriores (mínimo 7) ≥ `z_threshold` | `WARNING`; `CRITICAL` se ≥ 3 |

A resposta também traz `series[]` com a média diária, a **média móvel** (`window` dias, 2 a 30) e o z-score de temperatura e umidade.

`GET /api/v1/dashboard/forecast` devolve a **projeção dos próximos dias** (temperatura e umidade). Se há um modelo de machine learning ativo, ele é usado; senão, a projeção estatística (Holt-Winters ou tendência linear). A resposta traz `modelKind` (`ml` ou `statistical`), `model`, `confidenceLevel`, `metrics` (MAE/RMSE/R² do backtest) e `predictions[]` com faixa `Low`/`High`. Exige ao menos 7 dias completos; sem isso responde `available: false`.

## Modelos preditivos

Três camadas, todas calculadas sobre o histórico real da estação (a API Java busca no ThingSpeak/MySQL). **Nenhuma é previsão meteorológica**: são projeções do histórico da estação, sem chuva, solo ou radiação medida.

### Estatística (`services/forecasting.py`)

Holt-Winters com tendência amortecida e sazonalidade semanal quando há ≥ 21 dias completos; abaixo disso, tendência linear. Intervalo de confiança de 95% a partir dos resíduos do *backtest* (6 origens móveis). Métricas MAE, RMSE e R² por alvo (temperatura e umidade). A umidade é limitada a 0–100%.

### Machine learning (`services/ml.py`)

`scikit-learn` (Random Forest e Gradient Boosting) com **20 features**: lags de temperatura/umidade (1, 2, 3, 7 dias), médias móveis, dia da semana, dia do ano e tendência. O treino compara os dois algoritmos por backtest e seleciona o melhor (ou o escolhido em `algorithm`). O modelo ativo é persistido em `MODEL_STORAGE_DIR` (`active.joblib` + `active.json` com metadados e métricas), com escrita atômica e `asyncio.Lock`.

- `POST /api/v1/models/train` (`models.manage`): exige `MODEL_MIN_TRAIN_DAYS` dias completos (padrão 60); abaixo disso responde **409**. Corpo: `{ "algorithm": "auto|random_forest|gradient_boosting", "horizonDays": 1..7 }`.
- `GET /api/v1/models/status` (`analytics.view`): dias completos, se o ML está habilitado, e o modelo ativo com métricas e candidatos.
- `GET /api/v1/models/forecast` (`analytics.view`): projeção do modelo ativo (ou estatística), `horizon` 1 a 7.
- `DELETE /api/v1/models/active` (`models.manage`): remove o modelo ativo; as projeções voltam à camada estatística.

Treino e remoção geram **auditoria** no Java (`POST /api/audit-events`, best-effort: uma falha de auditoria não derruba a operação).

### Agronômica (`services/agronomy.py`)

`GET /api/v1/agronomy/plantations` cruza cada plantação real (da API Java) com o histórico climático:

- **GDD** acumulado desde o plantio (base 10 °C, teto 35 °C) e progresso até `target_gdd` (padrão 1500).
- **Janela de colheita** projetada pelo ritmo recente (P75/média/P25), com status `REACHED`/`PROJECTED`/`BEYOND_HORIZON`/`INSUFFICIENT_DATA`.
- **Risco de míldio/oídio** pelas horas favoráveis recentes.
- **Irrigação**: ET0 de Hargreaves (usa `VINEYARD_LATITUDE`), ETc = ET0·Kc (`CROP_COEFFICIENT`) e DPV.

A resposta traz `assumptions[]` com as hipóteses usadas. Calibre `target_gdd` e Kc por variedade com um agrônomo.

### Limitações (leia antes de usar os números)

- Só existem **temperatura e umidade** (ThingSpeak, `field1` e `field2`). Não há chuva, molhamento foliar, umidade do solo nem radiação.
- **Estresse hídrico** é uma aproximação pelo déficit de pressão de vapor (DPV) do ar. Não mede a água disponível no solo. No semiárido, tardes quentes e secas passam de 3 kPa com frequência: ajuste os limites se o alerta disparar demais.
- **Risco de míldio e oídio** usa horas de temperatura e umidade favoráveis como substituto do molhamento foliar. É um indicativo, não um modelo validado em campo.
- **Geada** raramente ocorre no Vale do São Francisco; a regra existe para outras regiões e para falhas de sensor.
- A **previsão** é uma tendência estatística simples, não previsão meteorológica, e não foi comparada com outros métodos.
- Os limites (faixas de temperatura, horas, DPV, `target_gdd`) são valores de referência e devem ser calibrados com um agrônomo.
- **Dias completos** têm leitura em pelo menos 18 das 24 horas. Dias incompletos aparecem em `days[]`, mas não entram na soma de GDD nem nas anomalias; se houver algum, o acumulado é um valor mínimo. Leituras `REJECTED` são descartadas e contadas em `rejectedRecords`.
- A API Java devolve no máximo **5000 leituras por consulta** (as mais antigas do período). Os endpoints de indicadores, alertas e previsão dividem o período em consultas menores quando isso acontece, para não perder os dias mais recentes. `/climate/history` e os dashboards antigos ainda usam uma consulta só.
- Os dias são fechados no **fuso local** (`CLIMATE_UTC_OFFSET_HOURS`, padrão -3), diferente das séries de `/climate/history`, que agregam em UTC.

## Configuração (`.env`)

| Variável | Padrão | Para quê |
|---|---|---|
| `JAVA_API_URL` | `http://localhost:8080` | Endereço da API Java |
| `INTERNAL_API_KEY` | (vazio) | Chave de serviço, igual à do Java (mín. 32 caracteres) |
| `APP_ENV` | `development` | `production` exige `CORS_ALLOWED_ORIGINS` explícito |
| `CORS_ALLOWED_ORIGINS` | (vazio) | Origens do frontend, separadas por vírgula. Não aceita `*` |
| `CORS_ALLOW_CREDENTIALS` | `false` | A API usa Bearer token, não cookies |
| `REQUEST_TIMEOUT_SECONDS` | `12` | Tempo máximo de cada chamada ao Java (1 a 60) |
| `JAVA_RETRY_ATTEMPTS` | `3` | Total de tentativas nas consultas ao Java (1 a 5; 1 desliga o retry) |
| `JAVA_RETRY_BACKOFF_SECONDS` | `0.25` | Espera inicial entre tentativas (dobra a cada uma) |
| `PROFILE_CACHE_TTL_SECONDS` | `45` | Cache do perfil do usuário (0 desliga; máx. 300) |
| `HISTORY_MAX_RAW_POINTS` | `5000` | Limite de pontos brutos no histórico |
| `CLIMATE_UTC_OFFSET_HOURS` | `-3` | Fuso local do vinhedo (-12 a 14), usado para fechar os dias nos indicadores |
| `MODEL_STORAGE_DIR` | `models_store` | Diretório do modelo de ML ativo (joblib + metadados JSON) |
| `MODEL_MIN_TRAIN_DAYS` | `60` | Mínimo de dias completos para treinar (30 a 365) |
| `MODEL_MAX_TRAIN_DAYS` | `730` | Máximo de dias de histórico no treino (60 a 1500) |
| `VINEYARD_LATITUDE` | `-9.4` | Latitude para o ET0 de Hargreaves (graus decimais) |
| `CROP_COEFFICIENT` | `0.8` | Coeficiente de cultura Kc para ETc = ET0·Kc |

> **Nunca suba o `.env` para o GitHub.** Ele já está no `.gitignore`. Use o `.env.example` como modelo.

## Confiabilidade e logs

- **Retry com backoff**: consultas (GET) ao Java são repetidas em caso de falha de conexão, timeout ou 502/503/504. A sincronização (POST) **nunca** é repetida, para não rodar duas vezes.
- **`X-Request-ID`**: cada requisição recebe um id único, devolvido no header da resposta, no campo `requestId` dos erros e em todas as linhas de log (`[request_id]`). Se um usuário reportar um erro, é só procurar o id no log.
- **Erros 500**: o traceback completo vai para o log (`logger.exception`), e o cliente vê só uma mensagem genérica.
- **`/health` vs `/ready`**: `/health` só diz que o processo está de pé. `/ready` confere a chave interna e se a API Java responde (`/actuator/health`, e qualquer resposta abaixo de 500 conta como "no ar").

## Testes e qualidade

```powershell
python -m ruff check .   # estilo e erros comuns
python -m mypy           # tipos
python -m pytest -q      # testes
```

O **CI** (`.github/workflows/ci.yml`) roda os três a cada push (qualquer branch) e em todo Pull Request, no Python 3.11 e 3.12. Veja também a seção [Deploy na nuvem](#deploy-na-nuvem) para o deploy automático e a infraestrutura como código.

## Docker

```powershell
docker build -t agroclima-python .
docker run -p 8000:8000 --env-file .env agroclima-python
```

Dentro do container, `localhost` é o próprio container. Para alcançar a API Java na sua máquina, use `JAVA_API_URL=http://host.docker.internal:8080` no `.env`.

## Deploy na nuvem

Sistema publicado e acessível durante todo o período de avaliação, com HTTPS (certificados gerenciados pelos provedores):

| O quê | URL |
|---|---|
| Frontend (SPA) | <https://agroclimacloud.netlify.app> |
| API Python (FastAPI) | <https://agroclima-backend-python.onrender.com> (`/docs`, `/health`, `/ready`) |
| API Java (Spring Boot) | <https://agroclima-backend-java-1.onrender.com> (`/actuator/health`) |

### Provedor, serviços e modelo de serviço de cada um

Definições seguem o NIST SP 800-145: **IaaS** = o cliente gerencia SO, rede e aplicações; **PaaS** = o provedor gerencia infraestrutura e runtime e o cliente só desenvolve/implantar a aplicação; **SaaS** = aplicação pronta, consumida via web/API.

| Componente | Serviço e provedor | Modelo | Justificativa |
|---|---|---|---|
| Frontend (SPA estática) | **Netlify** — Netlify (build + deploy a partir do Git, CDN global, TLS automático) | **PaaS** | Não há servidor para administrar: o Netlify empacota o site e distribui pela CDN; o time só publica o código. É PaaS (não IaaS — nada de VM/SO para gerir — e não SaaS — não é uma aplicação pronta; o código é nosso). |
| API analítica Python | **Render Web Service** (Docker, free tier) — `agroclima-backend-python` | **PaaS** | O Render gerencia host, runtime, TLS, health check e reinício do container; o time entrega apenas a imagem/Dockerfile. Alternativa IaaS (VM no EC2/GCE) exigiria gerir SO, patches e proxy reverso — sem ganho para esta escala. |
| API de domínio Java | **Render Web Service** (Docker, free tier) — `agroclima-backend-java-1` | **PaaS** | Mesma justificativa: runtime gerenciado e deploy a partir do repositório; o `systemd`/SO ficam com o provedor. |
| Banco de dados | **MySQL 8 no Railway** (serviço de banco provisionado, credenciais e rede gerenciadas pelo Railway) | **PaaS** (DBaaS, subtipo de PaaS) | Banco gerenciado, sem instalação/patching manual; o Railway cuida de backup/snapshot e exposição de rede. O Render não oferece MySQL gerenciado (só PostgreSQL), então o MySQL ficou no Railway. DBaaS é PaaS de dados: o cliente não administra o servidor de banco. |
| Fonte climática | **ThingSpeak** (canal 3499301, `field1` temperatura, `field2` umidade) | **SaaS** | Serviço/API prontos consumidos pelo Java por HTTPS a cada 5 min; o time não mantém broker MQTT nem coletor próprio. |
| CI/CD e versionamento | **GitHub + GitHub Actions** | **SaaS** | Repositórios, Actions, secrets e histórico de execuções como serviço gerenciado. |
| Armazenamento de objetos | **Não aplicável** | — | O sistema **não recebe upload de arquivos** de usuários: os CSVs de dados vivem no repositório (`data/`) e os exports (CSV/Excel) são gerados em memória e devolvidos como resposta HTTP. Se um dia houver upload (laudos, fotos de plantação), o alvo natural é **Render Disk** (pago) ou **S3/R2** — ver "Dificuldades e próximos passos" no relatório. |

**Modelo de implantação: nuvem pública, multicloud** (Netlify + Render + Railway + ThingSpeak). Justificativa: todos os serviços rodam em nuvens públicas multi-tenant dos provedores; a composição multicloud foi escolhida porque (1) mantém o custo em US$ 0–5/mês aproveitando free tiers complementares; (2) cada provedor é especializado no seu papel (CDN estático, PaaS de containers, MySQL gerenciado); (3) não há dados regulados que exijam nuvem privada, e não faz sentido pagar por uma VPC/VPN para este porte. Uma alternativa single-cloud (tudo no Render + PostgreSQL) também seria viável, mas exigiria migrar o MySQL para PostgreSQL (Flyway + Hibernate) sem ganho funcional.

### Arquitetura na nuvem

![Diagrama da arquitetura na nuvem](docs/diagrama-arquitetura-nuvem.png)

Fluxo resumido:

1. `Git push` → GitHub Actions (`CI`): instala dependências, `ruff`, `mypy`, `pytest` (Python 3.11/3.12) e `docker build` + smoke test de `/health`.
2. CI verde na `main` → deploy automático: **Render** via `autoDeploy` do `render.yaml` (ou via deploy hook no workflow `Deploy (Render)`); **Netlify** faz build e publica o frontend a cada push na `main`.
3. O navegador carrega a SPA do Netlify e chama as APIs do Render **diretamente** (CORS libera apenas `https://agroclimacloud.netlify.app`), usando `Authorization: Bearer <JWT>`; o JWT é validado na API Java.
4. A API Python valida o token consultando `/api/auth/me` na Java e busca as leituras via HTTP com `X-Internal-Api-Key` (nunca toca no banco).
5. A API Java persiste no **MySQL do Railway** (JDBC + TLS) e faz *polling* do **ThingSpeak** (SaaS) a cada 5 minutos, gravando as leituras no MySQL.

### Como o pipeline funciona e onde ver as execuções

Workflows deste repositório (`.github/workflows/`):

| Workflow | Quando roda | O que faz |
|---|---|---|
| `CI` | a cada push (qualquer branch) e em todo PR | instala dependências; `ruff check`; `mypy`; `pytest` (3.11 e 3.12); build da imagem Docker e smoke test do `/health` |
| `Deploy (Render)` | CI verde na `main` (`workflow_run`) ou manual (`workflow_dispatch`) | aciona o Deploy Hook do Render apenas se `RENDER_DEPLOY_HOOK_URL` estiver configurado (senão, registra o aviso e sai em verde) |
| `Monitoramento (uptime)` | a cada 30 min (`schedule`) e manual | falha a execução se o frontend ou as APIs não responderem 200 — funciona como **alerta** externo ao provedor |

Os Java e o frontend têm workflows equivalentes prontos para copiar em [`docs/entrega/`](docs/entrega/INSTRUCOES-ENTREGA.md).

- **Ver execuções:** aba **Actions** deste repositório (histórico preservado; nada de apagar runs).
- **Deploy do Render:** serviço → **Events** (deploys) e **Logs** (runtime). O `request_id` de cada requisição aparece nos logs e na resposta (`X-Request-ID`) para correlacionar com erros do usuário.
- **Deploy da Netlify:** site → **Deploys** (build logs + preview por commit).
- Badge do CI: `![CI](https://github.com/Priscila319/AgroClima_Backend_Python/actions/workflows/ci.yml/badge.svg)`

**Importante — escolha UM mecanismo de deploy para o Render** (evite deploys duplicados):

- **A (padrão):** `autoDeploy: true` no `render.yaml` — o Render faz deploy a cada push na `main`. Nada a configurar.
- **B (deploy gated pelo CI):** desligue o Auto-Deploy no painel do Render e configure o segredo `RENDER_DEPLOY_HOOK_URL` (serviço → Settings → Deploy Hook) em GitHub → Settings → Secrets and variables → Actions. O `deploy.yml` só dispara depois do `CI` verde.

### Como refazer o deploy do zero

1. **Fork/clone** dos três repositórios (Python, Java, frontend).
2. **Railway:** New Project → **Provision MySQL**. Anote `MYSQLHOST`, `MYSQLPORT`, `MYSQLUSER`, `MYSQLPASSWORD`, `MYSQLDATABASE` e monte a URL JDBC: `jdbc:mysql://<host>:<port>/<database>` (SSL conforme o painel; use `REQUIRED`).
3. **Render → API Java:** New → **Blueprint** apontando para o repositório Java (ver `docs/entrega/java/render.yaml`). Configure no painel (nunca no código): `DATABASE_URL`, `DATABASE_USER`, `DATABASE_PASSWORD`, `JWT_SECRET`, `INTERNAL_API_KEY`, `FIELD_ENCRYPTION_KEY`, `INITIAL_ADMIN_EMAIL`, `INITIAL_ADMIN_PASSWORD`, `CORS_ALLOWED_ORIGINS=https://agroclimacloud.netlify.app`, `SEED_CLIMATE_ENABLED=false`. O Flyway cria as tabelas no primeiro boot.
4. **Render → API Python:** New → **Blueprint** apontando para este repositório (usa o `render.yaml` da raiz). Configure no painel o segredo `INTERNAL_API_KEY` (o mesmo da API Java, ≥ 32 caracteres). `APP_ENV=production`, `JAVA_API_URL=https://agroclima-backend-java-1.onrender.com` e `CORS_ALLOWED_ORIGINS=https://agroclimacloud.netlify.app` já vêm do `render.yaml`.
5. **Netlify:** Add new site → Import an existing project → repositório frontend. Build command `npm run build`, publish directory `dist` (ver `docs/entrega/frontend/netlify.toml`). O branch de produção é a `main`.
6. **Verificar:** `curl https://agroclima-backend-python.onrender.com/health` → 200; `curl https://agroclima-backend-python.onrender.com/ready` → 200 `READY`; `curl https://agroclima-backend-java-1.onrender.com/actuator/health` → `{"status":"UP"}`; abra <https://agroclimacloud.netlify.app> e faça login com o admin inicial.
7. **Ambientes separados:** desenvolvimento local usa `.env` (copiado de `.env.example`) com `APP_ENV=development` e origens locais; produção usa `APP_ENV=production` + variáveis do painel. Nunca há as mesmas chaves nos dois ambientes.

### Variáveis de ambiente necessárias (sem valores reais)

Somente os **nomes** — os valores ficam nos painéis do Render/Railway/Netlify e nos GitHub Secrets. Modelo completo em [`.env.example`](.env.example).

**API Python (Render):** `APP_ENV=production`, `JAVA_API_URL`, `INTERNAL_API_KEY` (segredo), `CORS_ALLOWED_ORIGINS=https://agroclimacloud.netlify.app`, `CORS_ALLOW_CREDENTIALS=false`, `REQUEST_TIMEOUT_SECONDS`, `JAVA_RETRY_ATTEMPTS`, `JAVA_RETRY_BACKOFF_SECONDS`, `PROFILE_CACHE_TTL_SECONDS`, `HISTORY_MAX_RAW_POINTS`, `CLIMATE_UTC_OFFSET_HOURS`, `MODEL_STORAGE_DIR`, `MODEL_MIN_TRAIN_DAYS`, `MODEL_MAX_TRAIN_DAYS`, `VINEYARD_LATITUDE`, `CROP_COEFFICIENT`.

**API Java (Render):** `PORT=8080`, `SERVER_ADDRESS=0.0.0.0` (obrigatório no Render — no local é `127.0.0.1`), `DATABASE_URL`, `DATABASE_USER`, `DATABASE_PASSWORD`, `DATABASE_SSL_MODE=REQUIRED`, `JWT_SECRET`, `JWT_TTL_MINUTES`, `INTERNAL_API_KEY` (mesmo da Python), `FIELD_ENCRYPTION_KEY`, `INITIAL_ADMIN_EMAIL`, `INITIAL_ADMIN_PASSWORD`, `SWAGGER_ENABLED=false`, `CORS_ALLOWED_ORIGINS=https://agroclimacloud.netlify.app`, `THINGSPEAK_ENABLED`, `THINGSPEAK_CHANNEL_ID`, `THINGSPEAK_READ_API_KEY`, `THINGSPEAK_POLL_INTERVAL_SECONDS`, `SEED_CLIMATE_ENABLED=false`.

**Frontend (Netlify/build):** `VITE_API_JAVA_BASE`, `VITE_API_PYTHON_BASE` (por padrão `/api/java` e `/api/python`; em produção com chamadas diretas, as bases absolutas dos serviços do Render) — ver `docs/entrega/frontend/`.

**GitHub Actions:** `RENDER_DEPLOY_HOOK_URL` (opcional, mecanismo B). Nenhum dos workflows exige outros segredos.

### Logs e verificação de saúde

| Verificação | URL/onde | Resultado esperado |
|---|---|---|
| Liveness Python | `GET /health` | 200 com `service`, `javaApiConfigured`, `internalKeyConfigured` |
| Readiness Python | `GET /ready` | 200 `READY` (503 com `checks` se o Java estiver fora ou a chave ausente) |
| Liveness/readiness Java | `GET /actuator/health` | `{"status":"UP"}` (probes habilitadas) |
| Logs Python | Render → `agroclima-backend-python` → **Logs** | linhas com `[request_id]`; `X-Request-ID` na resposta correlaciona com o erro do usuário |
| Logs Java | Render → `agroclima-backend-java-1` → **Logs** | `logging.level` em `INFO`/`WARN`; stacktraces nunca expostas ao cliente |
| Logs de deploy | Render **Events** · Netlify **Deploys** · Actions do GitHub | histórico de deploys e de builds |
| Alerta | workflow `Monitoramento (uptime)` (cron 30 min) | execução vermelha = serviço fora → notificação por e-mail de falha do GitHub Actions |

### Dados, backups e segurança

- **Banco gerenciado:** MySQL 8 no Railway (conexão TLS; usuário de aplicação com privilégios apenas no schema `agroclima` — princípio do menor privilégio). Flyway versiona o schema (`V1__create_agroclima_schema.sql`); Hibernate valida (`ddl-auto=validate` em produção).
- **Backups:** snapshots/backups do Railway pelo painel (verificar se o plano contratado inclui) **+ dump lógico agendado** com [`scripts/backup_mysql.sh`](scripts/backup_mysql.sh) (`mysqldump --single-transaction`, gzip, retenção de 14 dias). Schema pode ser recriado pelo Flyway; dados, não. O dump contém dados pessoais — manter fora do Git, com permissão 700/600.
- **Segredos:** nenhum segredo no repositório (histórico auditado). Chaves vivem no Render/Railway (variáveis do provedor) e no GitHub Secrets; o `.env.example` documenta apenas os nomes. Se uma chave vazar, **revogar e rotacionar imediatamente** — apagar o commit não resolve.
- **Menor privilégio:** JWT stateless com BCrypt; contas desativadas perdem acesso; RBAC com permissões por rota (`users.manage`, `rbac.manage`, `settings.manage`, `logs.read`, `models.manage` etc.); escopo por dono em plantações; telefones cifrados com AES-256-GCM (`FIELD_ENCRYPTION_KEY`); senha de serviço (`INTERNAL_API_KEY`) só no par Python↔Java; Swagger desligado em produção; CORS explícito sem wildcard; contêineres rodam como usuário não-root (uid 10001/10002).
- **Pipeline público, segredos fora:** o CI não usa segredos de produção; o deploy hook é o único segredo e é opcional.

### Escalabilidade e limites atuais

- **Plano free (atual):** 512 MB RAM e CPU compartilhada por web service; após **15 min sem tráfego o serviço "hiberna"** e a primeira requisição seguinte leva ~30–60 s (cold start). O workflow de uptime (30 min) reduz as janelas de hibernação durante a avaliação.
- **Escala vertical:** basta trocar o plano do serviço no Render (Starter → Standard → Pro) — sem mudar código. Horizontal: `numInstances > 1` (planos pagos); as APIs são stateless (JWT, sem sessão no servidor), então múltiplas instâncias funcionam.
- **Ponto de atenção horizontal:** o diretório `MODEL_STORAGE_DIR` é disco local e efêmero; com múltiplas instâncias, cada uma teria seu modelo de ML. Soluções: disco persistente pago no Render (`disk:` no Blueprint), ou mover `MODEL_STORAGE_DIR` para armazenamento compartilhado (S3/R2/GCS). O restante do estado da aplicação vive no MySQL (Railway).
- **Banco:** o Railway escala o MySQL com o plano (CPU/RAM/storage); conexões são pooled (HikariCP, `DATABASE_POOL_SIZE`). O Python faz retry com backoff nas consultas; o Java aplica lockout após falhas de login.
- **Frontend:** estático + CDN global do Netlify — escala horizontalmente por definição, sem custo por requisição típica.
- **Observação de capacidade:** o gargalo real sob carga é o MySQL e o polling do ThingSpeak (intervalo mínimo conforme os termos do SaaS), não as APIs.

### Estimativa de custos (mensal, em dólar)

Cotação de referência R$ 5,20 ≈ US$ 1,00. Valores do tier vigente no momento da escrita; **confirmar na calculadora de cada provedor e anexar as capturas** (ver checklist em `docs/entrega/INSTRUCOES-ENTREGA.md`): [Render](https://render.com/pricing) · [Railway](https://railway.com/pricing) · [Netlify](https://www.netlify.com/pricing/).

**Cenário 1 — uso atual** (avaliação, baixo tráfego, free tiers)

| Item | Plano | US$/mês |
|---|---|---|
| API Python (Render web service) | Free (750 h, spin-down) | 0,00 |
| API Java (Render web service) | Free (750 h, spin-down) | 0,00 |
| Frontend (Netlify) | Free (100 GB banda, 300 min build) | 0,00 |
| MySQL (Railway) | Hobby (US$ 5 de uso incluídos; consumo mínimo) | 5,00 |
| ThingSpeak | Free (uso acadêmico) | 0,00 |
| GitHub + Actions (repo público) | Free (minutos ilimitados em repos públicos) | 0,00 |
| Domínio próprio | Não usado (subdomínios gratuitos) | 0,00 |
| **Total** | | **≈ US$ 5,00** (≈ R$ 26) |

**Cenário 2 — 10× usuários** (10× volume de requisições/banda; ainda ambiente único)

| Item | Plano | US$/mês |
|---|---|---|
| API Python (Render) | Starter (0,5 CPU · 512 MB · sem spin-down) — upgrade para Standard (2 GB) se CPU saturar (+US$ 18) | 7,00 |
| API Java (Render) | Starter — Standard se necessário (+US$ 18) | 7,00 |
| Frontend (Netlify) | Free até estourar 100 GB/mês; caso contrário Pro | 0,00–19,00 |
| MySQL (Railway) | Hobby com uso > incluído (CPU/RAM/egress) ≈ US$ 8–12; ou Pro US$ 20 | ≈ 10,00 |
| Egress extra (Render/Railway) | ~100–200 GB/mês incluídos/excedentes modestos | ≈ 0–10,00 |
| ThingSpeak | Free (limite anual de mensagens ainda ok) | 0,00 |
| GitHub | Free | 0,00 |
| **Total (conservador)** | | **≈ US$ 24–43** (≈ R$ 125–225) |
| **Total (confortável: Standard ×2 + Netlify Pro + Railway Pro)** | | **≈ US$ 89** (≈ R$ 463) |

Observações: (1) o free tier do Render limita 750 h/mês por serviço e hiberna — para a apresentação ao vivo, o cold start é o maior risco prático; (2) o cenário 2 assume o mesmo modelo de dados e o mesmo ThingSpeak, apenas mais usuários; (3) tributos sobre cobrança internacional não incluídos; (4) se o número de usuários crescer muito além disso, a arquitetura pede separação de ambientes (staging/produção), disco/objeto para o modelo de ML e possivelmente migração do MySQL para PostgreSQL gerenciado do Render — ver relatório técnico, seção 6.


## Estrutura

```
app/
  main.py              # criação da app, middlewares, /health e /ready
  config.py            # configurações (.env)
  models.py            # modelos de resposta e enum PlantationStatus
  errors.py            # formato padrão de erro
  logging_config.py    # request_id e formato dos logs
  cache.py             # cache curto do perfil
  api/routes.py        # rotas (finas: só chamam o service)
  services/
    dashboard.py       # regras dos dashboards
    analysis.py        # cálculos (Python puro)
    daily.py           # leituras -> dias locais (média horária, Tmin/Tmax)
    indicators.py      # graus-dia, risco de doença, janela de colheita
    alerts.py          # médias móveis, anomalias, geada, estresse hídrico, previsão
    forecasting.py     # Holt-Winters / tendência linear, backtest, intervalo de confiança
    ml.py              # Random Forest / Gradient Boosting, features de lag, ModelRegistry
    agronomy.py        # GDD por plantação, colheita, doença, irrigação (ET0/ETc/DPV)
    models.py          # orquestra status/treino/projeção/remoção + auditoria
  clients/java_api.py  # único ponto de acesso à API Java (com retry + auditoria)
tests/                 # pytest
pyproject.toml         # configuração de ruff, mypy e pytest
.github/workflows/     # CI
```

## Contribuindo

1. Crie uma branch a partir da `main`.
2. Antes de abrir o Pull Request, rode `ruff`, `mypy` e `pytest`. O CI roda os mesmos três.
3. Não commite o `.env`.

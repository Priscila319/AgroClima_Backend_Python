# Entrega final em nuvem — o que falta fazer (checklist da equipe)

Este diretório contém o que **não** pôde ser aplicado dentro deste repositório, porque os outros componentes do PI vivem em outros repositórios. Nada aqui contém segredos.

**Prazo do professor:** entrega no AVA de 01/12/2026 a 04/12/2026. A contribuição final no AVA é um link do repositório + URL do sistema + relatório PDF (`relatorio-nuvem-agroclima.pdf`, na raiz deste repositório).

---

## 1. O que já está pronto neste repositório (Python)

- `render.yaml` — Blueprint do Render (IaC): `healthCheckPath=/health`, `autoDeploy: true` na `main`, variáveis não secretas versionadas e segredos como `sync: false`.
- `.github/workflows/ci.yml` — lint + tipos + testes + build Docker a **cada push e PR** (antes só rodava na `main`).
- `.github/workflows/deploy.yml` — deploy gated pelo CI na `main` (opcional; ver seção B do README).
- `.github/workflows/uptime.yml` — verificação de saúde a cada 30 min (alerta por falha de execução).
- `scripts/backup_mysql.sh` — dump lógico do MySQL (Railway) com retenção de 14 dias.
- `docs/diagrama-arquitetura-nuvem.png` — diagrama usado no README e no relatório.
- `README.md` — seção **Deploy na nuvem** com os 8 itens exigidos pelo professor.
- `relatorio-nuvem-agroclima.pdf` — relatório técnico (ABNT).
- Repositório é **público** → o professor (0x03c1) já consegue auditar; se um dia ficar privado, adicionem-no como colaborador antes do prazo.

## 2. Repositório Java (AgroClima_backend_Java)

1. Copie `java/render.yaml` → raiz do repo como `render.yaml`.
2. Copie `java/ci.yml` → `.github/workflows/ci.yml`.
3. **Atenção (produção):** no painel do Render, confirme/defina:
   - `SEED_CLIMATE_ENABLED=false` — o padrão do código é `true` e insere **26.280 leituras fictícias**. Se a API já subiu com o padrão, apague o seed: `DELETE FROM climate_reading WHERE entry_id BETWEEN 9000001 AND 9026280;`
   - `SPRING_JPA_HIBERNATE_DDL_AUTO=validate` (nunca `update` em produção; a variável faz *relaxed binding* no Spring Boot).
   - `SERVER_ADDRESS=0.0.0.0`, `DATABASE_SSL_MODE=REQUIRED`, `SWAGGER_ENABLED=false`, `CORS_ALLOWED_ORIGINS=https://agroclimacloud.netlify.app`.
   - `DATABASE_URL` no formato `jdbc:mysql://<host>:<porta>/<database>` (copie os dados de conexão do Railway) com `sslMode=REQUIRED` se o provedor exigir.
   - `JWT_SECRET`, `INTERNAL_API_KEY` (o **mesmo** do Python), `FIELD_ENCRYPTION_KEY`, `INITIAL_ADMIN_PASSWORD`, `THINGSPEAK_READ_API_KEY` — todos `sync: false` (segredo).
4. Deploy automático: o Blueprint já traz `autoDeploy: true` (push na `main` → deploy). Alternativa gated: copie o padrão do `deploy.yml` daqui e crie `RENDER_DEPLOY_HOOK_URL` no repo Java.
5. Verifique: `curl https://agroclima-backend-java-1.onrender.com/actuator/health` → `{"status":"UP"}`.
6. **Commits:** todos os integrantes precisam de commits nesse repo também (o professor audita).

## 3. Repositório frontend (AgroClima_frontend)

1. Copie `frontend/netlify.toml` → raiz do repo (build `npm run build`, publish `dist`, Node 22, cabeçalhos de segurança, bases das APIs do Render).
2. Copie `frontend/ci.yml` → `.github/workflows/ci.yml` (npm ci → testes → build a cada push/PR).
3. No Netlify, **ou** aplique o `netlify.toml` via *import from Git* (site conectado ao repo → build automático a cada push na `main`), **ou** configure manualmente: Build command `npm run build`, Publish directory `dist`.
4. Se for manter a opção de build com variáveis, confira no Netlify (Site settings → Environment variables): `VITE_API_JAVA_BASE=https://agroclima-backend-java-1.onrender.com` e `VITE_API_PYTHON_BASE=https://agroclima-backend-python.onrender.com`. O CORS é responsabilidade das APIs (já libera a origem Netlify), não do Netlify.
5. Verifique: abrir <https://agroclimacloud.netlify.app> em janela anônima e fazer login.

## 4. Railway (MySQL de produção)

1. O projeto já existe (`https://railway.com` → projeto do AgroClima → serviço MySQL).
2. Copie as credenciais em **Connect → Variables / Connection string** e monte a `DATABASE_URL` JDBC para a API Java.
3. **Backups** (o professor pergunta "como os backups são feitos"):
   - Use os backups/snapshots do próprio Railway pelo painel (se o plano contratado incluir) **e**/ou
   - Agende o `scripts/backup_mysql.sh` deste repo em uma máquina segura do time ou como tarefa agendada (cron), apontando para o MySQL do Railway:
     `MYSQL_HOST=... MYSQL_PORT=3306 MYSQL_USER=... MYSQL_PASSWORD=... MYSQL_DATABASE=railway ./scripts/backup_mysql.sh /backups/agroclima`
   - Retenção padrão: 14 dias. **Nunca** suba `.sql.gz` para o Git (contém dados pessoais; telefones são cifrados, e-mails e plantações não).
   - Teste a restauração uma vez em um MySQL local para valer o procedimento (e citar no relatório/apresentação).
4. Schema: o Flyway recria as tabelas; os **dados** vêm dos dumps/snapshots.
5. Menor privilégio: crie um usuário de aplicação com privilégios só no schema (`GRANT SELECT,INSERT,UPDATE,DELETE ON railway.* TO 'agroclima_app'@'%'`) em vez de usar o root do Railway na aplicação. Se usar root por simplicidade no free tier, documente como dívida técnica.

## 5. Verificação ponta a ponta (faça antes de gravar o comprovante)

Em **janela anônima**:

1. `https://agroclimacloud.netlify.app` abre.
2. `POST https://agroclima-backend-java-1.onrender.com/api/auth/login` com o admin → token; `GET /actuator/health` → UP.
3. `GET https://agroclima-backend-python.onrender.com/health` → 200; `GET /ready` → `READY`.
4. Login pelo frontend; dashboards carregam (prova que CORS + JWT + Python↔Java funcionam).
5. Actions: última execução do `CI` na `main` **verde** nos três repos.
6. `git shortlog -sne --all` em cada repo — **todos os integrantes listados**. Se faltar alguém, peça commits pequenos (docs, ajustes) dessa pessoa neste mês (commits vazios/mentira não colam na auditoria).

## 6. Checklist do AVA (quem for entregar, 01–04/12/2026)

1. Texto: nome da equipe, nome completo dos integrantes, **link do repositório** (principal) e **URL do sistema** (`https://agroclimacloud.netlify.app`).
2. Anexar `relatorio-nuvem-agroclima.pdf` (este diretório está na raiz do repo Python; renomeie para `relatorio-nuvem-<nome-da-equipe>.pdf` se preferir seguir o padrão do professor).
3. **Testar o repositório e a URL em janela anônima** (público) — ou confirmar que o professor (0x03c1) tem acesso (privado).
4. Enviar e guardar o comprovante.
5. **Prazo:** commits após 04/12/2026 não entram na avaliação. Façam as mudanças de última hora ANTES e verifiquem que o deploy subiu (Render → Events → "Live"; Netlify → Deploys → "Published").
6. Não apaguem histórico de Actions/commits; se uma chave vazar, **revoguem na hora**.

## 7. Capturas para o relatório (seção 5 — Custos)

O relatório estima os custos a partir das tabelas públicas de preço. Tirem 3 capturas (2 min cada) e anexem/referenciem:

1. Calculadora do **Render** (https://render.com/pricing) com 2 web services Free (atual) e 2 Starter (10×).
2. Página de planos do **Railway** (https://railway.com/pricing) — Hobby US$ 5.
3. Página do **Netlify** (https://www.netlify.com/pricing/) — Free/Pro.

Salvem em `docs/capturas/` (png) e citem na seção de custos do relatório — ou anexem no AVA junto com o PDF.

## 8. Apresentação (01–04/12/2026) — roteiro de 10 min

1. Sistema no ar: login → dashboard → indicador (GDD) → alerta de geada/estresse.
2. **Alteração ao vivo exigida**: fazer um commit pequeno e visível (ex.: mudar um texto na página inicial do frontend), push na `main`, abrir a aba **Actions**, mostrar o `CI` rodando, e o deploy automático publicar (Render **Events** / Netlify **Deploys**). Depois atualizar a página anônima e mostrar a mudança.
3. Perguntas prováveis do professor (estudem pelo README, seção Deploy na nuvem):
   - Modelos de serviço (IaaS/PaaS/SaaS) de cada componente — tabela no README.
   - Por que multicloud de nuvem pública e não tudo no Render (Railway tem MySQL gerenciado; Render só Postgres).
   - Como o deploy automático funciona (push na main → CI → autoDeploy/deploy hook).
   - Onde ficam os segredos (GitHub Secrets + variáveis do provedor; `.env.example` sem valores).
   - Como os backups do MySQL são feitos (snapshot Railway + `scripts/backup_mysql.sh`).
   - O que acontece se hibernar (cold start no free tier) e como escalar (vertical: plano; horizontal: instâncias; gargalo: MySQL e disco efêmero do modelo de ML).
   - Quanto custa nos dois cenários (README, tabela de custos).
4. Quem não tiver feito nada no repositório será perguntado — combinem antes o que cada um explica.

## 9. Dívidas técnicas e próximos passos (honestidade para a apresentação)

- Cold start do free tier nos 3 serviços; solução: Starter (US$ 7 cada) ou manter o workflow de uptime.
- Modelo de ML persistido em disco efêmero no Render → mover para disco persistente pago ou object storage (S3/R2).
- Migração futura: MySQL (Railway) → PostgreSQL gerenciado do Render, se quiserem tudo em um provedor.
- Sem storage de objetos porque não há upload de arquivos hoje; criar quando houver fotos/laudos.
- Backups do MySQL ainda manuais/agendados por script — ideal: PITR gerenciado (planos superiores do Railway ou Aiven).

# KindOps 2 · jedan GitHub repo, main

Codex paket sa 24 zadatka za lokalni kind klaster. Uključeni su Python relay, stvarni Git diff filter, launcher dashboarda, početni YAML, testovi i praćenje. Kompletni instalacioni skriptovi, Tekton resursi, Argo Application i make ciljevi nastaju izvršavanjem promptova. Raspakivanje ništa ne pokreće.

## Početak u postojećem repou

Raspakuj ZIP u root aplikacije tako da se direktorijum KindOps/ nalazi pored Dockerfile-a. Ne pravi novi Git repo unutar njega. Ako već koristiš stari paket, prethodno ga izdvoji iz radnog stabla, sačuvaj tajne van Gita i pregledaj stare rezultate. Novi status počinje od 01 zbog promenjenog modela repoa. Ne prenosi stari config sa gitops ključem. Ne prepisuj postojeće Kustomize fajlove bez pregleda.

    git branch --show-current
    cd KindOps
    python3 -m unittest discover -s tests
    python3 run.py status
    python3 run.py next
    python3 run.py run

Koristi main. Runner pokreće Codex CLI u roditeljskom direktorijumu i automatski bira reasoning nivo. Zahteva prijavljen CLI. Jedan poziv obrađuje jedan zadatak. Pregledaj diff i tracking/evidence/01.md. Tek nakon provere izvrši python3 run.py done 01 pa ponovo python3 run.py run. Ako je korak blokiran, ponovi ga nakon rešavanja problema. ROADMAP.md ima linkove do svih zadataka. U interaktivnom Codex-u iz root-a traži da pročita KindOps/AGENTS.md, KindOps/MONOREPO.md, KindOps/DASHBOARDS.md i izvrši samo sledeći prompt iz python3 KindOps/run.py next.

## Tok

GitHub push → ngrok → relay → Git diff → Tekton checkout, test i BuildKit → Harbor → bot menja digest na main → Argo CD → Kubernetes rolling update. Ponovljeni webhook od bota staje pre Tektona. Argo CD prati kubernetes/overlays/local u istom repou. Detalji, pravila za paralelne promene i rollback su u [MONOREPO.md](MONOREPO.md).

| Neto izmena u push-u | Ishod |
|---|---|
| src/, tests/, Dockerfile, zavisnosti ili nepoznata putanja | Build |
| Samo kubernetes/, tekton/, argocd/, docs/, KindOps/ ili root README.md | Bez builda |
| Bot ažurira samo lokalni digest i anotaciju sa [skip ci] | Bez builda |
| Izmenjeni kod i manifesti, čak i uz [skip ci] | Build |
| Nedostupan Git ili nepoznat opseg | 503, proveri i ponovi isporuku |

## Lokalni pristup nakon instalacije

Iz root-a pokreni python3 KindOps/dashboards.py --open. Za proveru portova koristi --status. [DASHBOARDS.md](DASHBOARDS.md) opisuje pristup, sertifikate i gašenje. Argo CD koristi https://127.0.0.1:18443, Tekton http://127.0.0.1:19090, Harbor https://harbor.test:30443 i ngrok http://127.0.0.1:4040 dok je agent aktivan.

## Aktivacija

1. Pripremi Ubuntu, Docker Engine, Git, Python 3.10+, kind, kubectl, Helm, jq, curl, OpenSSL i ngrok. Prati generisani RUNBOOK.md. Posle zadatka 02 koristi make init iz root-a. U KindOps/.local/config.json upiši source u obliku OWNER/REPO, main, domen i tačan bot_login i numerički bot_id iz GitHub sender objekta. ID aplikacije ili instalacije nije sender.id.
2. Podesi GitHub App samo za ovaj repo. Write token koristi samo izolovani promoter. Zaštita main nije obavezna. Ako postoje pravila, moraju dozvoliti njegov fast-forward push. Čitanje za relay, checkout i Argo CD odvoji od pisanja. Koristi samo pouzdan kod na main.
3. Posle instalacije pokreni prvi ručni build sa poznatim SHA pre aktiviranja webhooka. Proveri digest u Harboru i prvi commit promocije. Tek onda aktiviraj Argo sync. Pokreni dashboarde.
4. Pre relay-a pripremi puni bare cache po zadatku 19. Iz KindOps/ za ručnu inicijalizaciju praznog cache-a koristi git init --bare .local/source.git pa git --git-dir=.local/source.git remote add origin https://github.com/OWNER/REPO.git sa stvarnim imenom. Za privatni repo obezbedi read-only credential helper. Relay koristi fetch bez prompta, prima do 2 MiB i obrađuje zahteve redom. Proveri Recent Deliveries kod kašnjenja. Za ručno pokretanje nakon listener port-forward-a koristi python3 starter/gateway.py iz KindOps/.
5. Pokreni make tunnel iz root-a. U GitHub Settings → Webhooks dodaj jedan HTTPS URL sa /github, application/json, SSL verification, push only i identičnu tajnu kao u KindOps/.local/webhook.secret i github-hook. Ne izlaži UI. Proveri ping i dva stvarna push-a. Za svaki očekuj jedan build, jedan commit promocije i nijedan build za SHA promocije. Proveri /version oba nova poda.

## Dokumentacija

[GitHub webhook potpisi](https://docs.github.com/en/webhooks/using-webhooks/validating-webhook-deliveries) · [Tekton](https://tekton.dev/docs/triggers/interceptors/) · [Dashboard](https://tekton.dev/docs/dashboard/tutorial/) · [Harbor](https://github.com/goharbor/harbor-helm) · [Argo CD](https://argo-cd.readthedocs.io/en/stable/user-guide/auto_sync/) · [ngrok](https://ngrok.com/docs/gateway/agent/web-inspection-interface)

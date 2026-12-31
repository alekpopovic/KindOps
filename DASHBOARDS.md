# Lokalni dashboardi

| Servis | Lokalna adresa | Pristup |
|---|---|---|
| Argo CD | https://127.0.0.1:18443 | argocd/argocd-server, 443, lokalni admin ili korisnik |
| Tekton Dashboard | http://127.0.0.1:19090 | tekton-pipelines/tekton-dashboard, 9097, read-only |
| Harbor | https://harbor.test:30443 | Portal i registry preko postojećeg kind mapiranja |
| ngrok Inspector | http://127.0.0.1:4040 | Dok radi lokalni agent sa web interfejsom |

Iz root-a posle implementacije i instalacije pokreni u zasebnom terminalu

    python3 KindOps/dashboards.py --open

Bez --open ispisuje adrese. Ctrl+C gasi samo dva port-forward procesa. Harbor ostaje dostupan dok radi klaster. Agent ngrok se pokreće odvojeno sa make tunnel. Ponovi --open tek nakon gašenja prethodnog launchera. Za pregled portova bez pokretanja koristi python3 KindOps/dashboards.py --status. TCP OK označava otvoren lokalni port, identitet servisa i HTTP spremnost proverava make ui-check nakon implementacije zadatka 09.

## Uslovi za instalaciju

- make cluster zapisuje UID namespace-a kube-system u KindOps/.local/cluster.uid i zaseban kubeconfig u KindOps/.local/kubeconfig. Launcher odbija pogrešan klaster.
- Na hostu upiši 127.0.0.1 harbor.test u /etc/hosts jednom. Dashboard koristi isti HTTPS port kao registry. Harbor admin lozinka se generiše lokalno. Ne koristi je u pipeline-u.
- Izdaj zasebne sertifikate za Harbor sa DNS SAN harbor.test i Argo CD sa IP SAN 127.0.0.1 i DNS SAN localhost. Za Argo koristi argocd-server-tls. Uvezi samo javni lokalni CA u namenski razvojni browser profil. Bez zaobilaženja TLS provera. Za inicijalni Argo admin pristup koristi generisani make argo-login u privatnom terminalu i odmah promeni lozinku.
- Tekton Dashboard instaliraj kao read-only. Na računaru sa više korisnika lokalni portovi mogu biti dostupni drugim lokalnim procesima. Ne čuvaj tajne u logovima Task-ova.
- ngrok agent veži lokalno na 127.0.0.1:4040. Lokalni pregled zahteva može sadržati izvorni payload i potpis. Pregled tela je isključen po podrazumevanom podešavanju. Za dijagnostiku sa testnim podacima koristi make tunnel INSPECT=1 umesto običnog tunela. Kada završiš, zaustavi agent i vrati podrazumevani režim. U javni tunel ide samo relay 127.0.0.1:18080.
- Ne koristi 0.0.0.0, javni Ingress ili ngrok za dashboarde. Lokalni UI treba da radi i kad je tunel ugašen, osim samog ngrok interfejsa.

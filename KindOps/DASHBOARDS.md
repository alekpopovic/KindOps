# Local dashboards

| Service | URL | Access |
|---|---|---|
| Argo CD | https://127.0.0.1:18443 | argocd/argocd-server 443, local account |
| Tekton Dashboard | http://127.0.0.1:19090 | tekton-pipelines/tekton-dashboard 9097, read-only |
| Harbor | https://harbor.test:30443 | portal and registry through the kind mapping |
| ngrok Inspector | http://127.0.0.1:4040 | local agent only |

From the root run `python3 KindOps/dashboards.py --open` in a separate terminal. Omit --open to print URLs, or use --status for TCP checks without starting forwards. TCP OK alone cannot establish identity or HTTP readiness. Use make ui-check. Ctrl+C stops only the two child forwards. Stop the launcher before restarting. Harbor remains available with the cluster. Only the inspector requires make tunnel.

- make cluster stores the kube-system UID in KindOps/.local/cluster.uid alongside kubeconfig. Reject mismatches.
- Add 127.0.0.1 harbor.test to /etc/hosts once. Never use the generated local Harbor administrator password in pipelines.
- Use a Harbor DNS SAN for harbor.test and separate argocd-server-tls with IP SAN 127.0.0.1 and DNS SAN localhost. Import only the public development CA into a dedicated development browser profile. Always verify TLS. Use make argo-login in a private terminal and immediately rotate the initial password.
- Keep Tekton Dashboard read-only. Other local processes may reach loopback. Keep secrets out of task logs.
- Bind the agent interface to 127.0.0.1:4040. Body inspection can reveal payloads and signatures. Enable make tunnel INSPECT=1 only with test data, then stop and restore defaults. Only relay traffic on 127.0.0.1:18080 may enter the tunnel. Never expose admin ports on wildcard addresses, public Ingress or ngrok.

# GitHub activation

Use one trusted repository on main. Only trusted users should have write access. Branch protection is optional. If enabled, allow the single selected-repository GitHub App to push fast-forward changes without bypassing other rules. Grant Contents write to that App alone. Give the checkout, relay and Argo separate Contents read credentials. Match bot_login and bot_id from signed sender.login and sender.id on an authentic promotion, never from Git authorship.

Keep the assigned domain in local config, with the ngrok token in KindOps/.local/ngrok.token. Run make relay and then make tunnel from separate terminals. Use ngrok 3.39.17. Expect one HTTPS endpoint forwarding only to http://127.0.0.1:18080. Verify http://127.0.0.1:4040 and /api/tunnels locally. No admin endpoint belongs in a tunnel. Inspection is off. Use make tunnel INSPECT=1 only with synthetic data and restart without inspection afterwards. Captured signatures and bodies are sensitive.

Under Settings → Webhooks → Add webhook, enter the URL from make webhook-url, application/json, exact webhook.secret contents, SSL verification enabled and push events only. Configure once. Check Recent Deliveries for a signed ping 200. With a dummy body, an unsigned JSON POST must fail and any unrelated path must return an error. Confirm the public root, /api/tunnels and dashboard paths do not return UI content. Check PipelineRun state after each source delivery.

On URL rotation stop the agent, update the assigned domain, restart and edit that same webhook. Check account limits, token, DNS, TLS and relay readiness on agent errors. Review missed events and Redeliver in order after recovery. Do not share request payloads or agent logs.

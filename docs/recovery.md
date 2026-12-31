# Recovery exercises

Use a disposable, trusted lab. Capture make baseline before each exercise. Keep unrelated traffic paused and retain run records. Inspect make diagnose without exporting secrets, pod logs or request bodies.

| Symptom | Check and action |
|---|---|
| 400, 403 or 413 | Verify exact JSON bytes, one signature header, repository, path and 2 MiB limit. Run make check-rejection after delivery settles. |
| 204 or duplicate | Compare SHA, net diff and accepted audit. Review existing run before a manual retry. |
| 503 or lost tunnel | Check full mirror access, ngrok agent and Recent Deliveries. Repair then Redeliver in order. |
| Stale or denied promotion | Compare fresh main, overlay history and App installation permissions. Never force a write. Rebuild the current intended SHA. |
| Unknown CA or image pull failure | Check SAN, node address and reader scope. Reapply make trust and registry after repairing certificates or access. |
| Pending pods | Check PVCs, scheduler reasons, available CPU, memory and disk. Free resources and retry admission. |
| Broken Dockerfile or robot | Wait for the failed run. Use make check-failure to require unchanged Git digest and original healthy pods. Restore credentials or fix source. |

A controlled retry of the same trusted SHA uses make run REVISION=<SHA> after checking the previous run and remote main. It generates a new name. Repeated builds must not overwrite a manual rollback.

## Rollback

Stop the tunnel and relay, freeze manual builds and wait for active runs to finish. Temporarily suspend the publisher App installation if other operators could start builds. Keep Argo self-heal enabled. Verify the previous digest still exists in Harbor. Start with a clean main at the latest promotion and capture make baseline. Inspect the promotion diff and revert only the commit changing the overlay.

    git pull --ff-only origin main
    git show --stat <promotion-SHA>
    git revert --no-edit <promotion-SHA>
    git diff --name-only HEAD^ HEAD
    git push origin HEAD:refs/heads/main

Confirm the only changed file is kubernetes/overlays/local/kustomization.yaml before pushing. Restart relay and tunnel with publication still suspended. Redeliver the missed rollback event and confirm 204 and zero new runs. Run make check-rollback after reconciliation. Verify the retained digest and revision against the intended earlier commit. A previous ReplicaSet can be reused. Restore App access only after validation and review any missed source pushes.

# Registry smoke test

Use a disposable local tag. With skopeo installed, run from the root after make registry. Stop on any unexpected result.

    set -eu
    state=$PWD/KindOps/.local
    certs=$(mktemp -d)
    cp "$state/ca.crt" "$certs/"
    src=docker://$(python3 -c 'import json; print(next(k+"@"+v for k,v in json.load(open("versions.lock.json"))["images"].items() if "busybox" in k))')
    dst=docker://harbor.test:30443/lab/probe
    skopeo copy --dest-cert-dir "$certs" --dest-authfile "$state/lab-builder.json" "$src" "$dst:check"
    skopeo inspect --cert-dir "$certs" --authfile "$state/lab-reader.json" "$dst:check" >/dev/null
    if skopeo copy --dest-cert-dir "$certs" --dest-authfile "$state/lab-reader.json" "$src" "$dst:denied"; then exit 1; fi

Confirm the rejection is permission denied. Verify kubelet access without an admin secret.

    PYTHONPATH=scripts python3 - <<'PY'
    from config import kube
    kube("-n","demo","run","registry-check","--rm","-i","--restart=Never","--image-pull-policy=Always",
         "--image=harbor.test:30443/lab/probe:check",'--overrides={"spec":{"imagePullSecrets":[{"name":"lab-reader"}],"automountServiceAccountToken":false}}',"--command","--","true")
    PY

Revoke expired or orphaned robots in Harbor, archive only their local auth files privately, then rerun make registry. Never reset credentials on an ordinary rerun.

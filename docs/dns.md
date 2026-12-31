# Development trust

Use sudoedit /etc/hosts to add one line containing `127.0.0.1 harbor.test`. Import only KindOps/.local/ca.crt into a dedicated browser profile. Keep ca.key offline when possible. Never distribute private keys. Use --cacert for curl. The kind node and pods need the node InternalIP. After node restart or address change run make trust again, compare getent and the pod probe and verify image pulls. Compare KindOps/.local/Corefile.backup before restoring any custom DNS changes. Rotate expired leaf pairs together and reapply Harbor and Argo TLS secrets.

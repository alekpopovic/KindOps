#!/bin/bash
set -euo pipefail
umask 077
cd KindOps/.local
[[ $(stat -c %a .) == 700 ]]
if [[ ! -e ca.crt && ! -e ca.key ]]; then
  openssl req -new -x509 -nodes -newkey rsa:3072 -days 1825 -subj '/CN=KindOps Development CA' \
    -addext basicConstraints=critical,CA:TRUE -addext keyUsage=critical,keyCertSign,cRLSign -keyout ca.key -out ca.crt
fi
issue() {
  local name=$1 san=$2
  if [[ ! -e $name.key && ! -e $name.crt ]]; then
    openssl req -nodes -new -newkey rsa:2048 -subj "/CN=$name" -keyout "$name.key" |
      openssl x509 -req -CA ca.crt -CAkey ca.key -days 365 -set_serial "0x$(openssl rand -hex 16)" \
        -extfile <(printf 'basicConstraints=CA:FALSE\nextendedKeyUsage=serverAuth\nsubjectAltName=%s\n' "$san") -out "$name.crt"
  fi
  [[ $(stat -c %a "$name.key") == 600 ]]
  openssl verify -purpose sslserver -CAfile ca.crt -verify_hostname "$name" "$name.crt"
  diff <(openssl x509 -in "$name.crt" -pubkey -noout) <(openssl pkey -in "$name.key" -pubout)
}
issue harbor.test DNS:harbor.test
issue localhost DNS:localhost,IP:127.0.0.1
openssl verify -CAfile ca.crt -verify_ip 127.0.0.1 localhost.crt

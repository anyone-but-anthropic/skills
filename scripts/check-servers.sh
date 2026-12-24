#!/usr/bin/env bash
set -euo pipefail
runner="$(pwd)/anyone-but-anthropic/scripts/run.py"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
HOME="$work" python3 -I "$runner" apply --profile maximum-protection --configs-only -y
cd anyone-but-anthropic-config
cat > nginx-test.conf <<'EOF'
events {}
http {
 include /fixtures/nginx.conf;
 server {
  listen 8080;
  include /fixtures/nginx-server.conf;
 }
}
EOF
cat >> Caddyfile <<'EOF'

:8080 {
    import anthropic_filter
    respond "OK"
}
EOF
printf 'defaults\n  mode http\n  timeout connect 5s\n  timeout client 5s\n  timeout server 5s\nfrontend web\n  bind :8080\n' > test.cfg
cat haproxy.cfg >> test.cfg
run_check() {
  docker run --rm --network none -v "$PWD:/fixtures:ro" "$@"
}
run_check nginx:stable-alpine nginx -t -c /fixtures/nginx-test.conf
run_check caddy:2-alpine caddy validate --config /fixtures/Caddyfile --adapter caddyfile
run_check haproxy:3.2-alpine haproxy -c -f /fixtures/test.cfg
run_check httpd:2.4-alpine sh -ec 'sed -i "s/^#LoadModule rewrite_module/LoadModule rewrite_module/" conf/httpd.conf; echo "Include /fixtures/apache.conf" >> conf/httpd.conf; httpd -t'

#!/usr/bin/env sh
# Rebuild every WebAssembly plugin and copy each module to plugins/<id>/plugin.wasm.
# Needs Rust with the wasm32-unknown-unknown target: rustup target add wasm32-unknown-unknown
set -eu
cd "$(dirname "$0")/.."
cargo build --locked --release --target wasm32-unknown-unknown
for dir in plugins/*/; do
    [ -f "$dir/Cargo.toml" ] || continue
    crate=$(sed -n 's/^name = "\(.*\)"/\1/p' "$dir/Cargo.toml" | head -n 1 | tr - _)
    cp "target/wasm32-unknown-unknown/release/$crate.wasm" "$dir/plugin.wasm"
    printf '%s/plugin.wasm: %s bytes\n' "${dir%/}" "$(wc -c < "$dir/plugin.wasm" | tr -d ' ')"
done

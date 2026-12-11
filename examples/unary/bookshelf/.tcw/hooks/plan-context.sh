#!/bin/sh
# A `generate:` binding: what this script prints becomes part of the plan
# stage's prompt. TCW_CONFIG_DIR is the folder that `file:` bindings in the
# declaring file are read from: the project's folder, for a binding in
# .tcw/tcw-config.yaml. The script names the prompt files found in the
# subfolders of .tcw/prompts/, by their path from .tcw/prompts/
# (lifecycle/spec.md), so the text holds no path from this machine.
printf 'Prompt files in .tcw/prompts:'
for f in "$TCW_CONFIG_DIR"/.tcw/prompts/*/*.md; do
    [ -f "$f" ] && printf ' %s' "${f#"$TCW_CONFIG_DIR"/.tcw/prompts/}"
done
printf '\n'

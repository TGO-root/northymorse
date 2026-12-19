#!/usr/bin/env zsh
# zsh entry point. The logic lives in setup.sh so both shells stay in sync.
exec bash "${0:A:h}/setup.sh" "$@"

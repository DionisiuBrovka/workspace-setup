if command -v eza >/dev/null 2>&1; then

    alias ls='eza --icons=auto --group-directories-first'

    alias l='eza -l --icons=auto --group-directories-first'

    alias ll='eza -lh --icons=auto --group-directories-first --git'

    alias la='eza -lah --icons=auto --group-directories-first --git'

    alias lt='eza -T --level=3 --icons=auto --group-directories-first'

    alias lta='eza -Ta --level=3 --icons=auto --group-directories-first'

    alias lg='eza -lah --git --icons=auto --time-style=relative'

    alias ld='eza -D --icons=auto'

    alias lf='eza -f --icons=auto'

    alias lp='eza -T --level=3 --git-ignore --icons=auto --group-directories-first'

fi

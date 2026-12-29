Output cli.gif
Set Shell bash
Set FontSize 15
Set Width 1000
Set Height 640
Set Padding 14
Set TypingSpeed 40ms
Set Theme "Dracula"
Hide
Type "export LANG=C.UTF-8 PS1='$ ' && cd $(mktemp -d) && clear"
Enter
Show
Type "mkdf 'my-app/{src/{api,models},docs/README.md,tests/test_api.py,.env}'"
Enter
Sleep 2s
Type "tree -a my-app"
Enter
Sleep 4s
Hide
Type "clear"
Enter
Show
Type "mkdf create my-stack docker fastapi vue postgresql traefik"
Enter
Sleep 3s
Type "ls my-stack"
Enter
Sleep 4s

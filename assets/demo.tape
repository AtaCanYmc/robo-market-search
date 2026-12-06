Output assets/demo.gif

Set Shell "zsh"
Set FontSize 14
Set Width 1100
Set Height 650
Set Padding 20
Set Theme "TokyoNight"
Set TypingSpeed 45ms

Hide
Type "source .venv/bin/activate && clear"
Enter
Sleep 500ms
Show

Type "robo-search version"
Enter
Sleep 2s

Type "robo-search search esp32 --limit 3"
Enter
Sleep 8s

Type "robo-search cart esp32 dht11 jumper"
Enter
Sleep 10s

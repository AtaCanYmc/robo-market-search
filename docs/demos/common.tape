# Ortak terminal ayarlari. Depo kokunden diger tape dosyalarinca Source edilir.
# Tek basina kaydetmeyin: Output ve sahneler senaryo dosyalarindadir.
Require bash
Set Shell "bash"
Set Width 1200
Set Height 760
Set FontSize 18
Set Padding 24
Set Framerate 15
Set TypingSpeed 35ms
Set Theme "TokyoNight"

# Kisisel shell gecmisine kayit yazma; harici LLM anahtarlarini alt surece aktarma.
Env HISTFILE "/dev/null"
Env TERM "xterm-256color"
Env FORCE_COLOR "1"
Env OPENAI_API_KEY ""
Env ANTHROPIC_API_KEY ""
Env GEMINI_API_KEY ""
Env GROQ_API_KEY ""
Env DEEPSEEK_API_KEY ""
Env ROBO_AGENT_KEY ""
Env ROBO_REDIS_URL ""

# Sanal ortam adi, kullanici adi ve yerel yol gorunmesin.
# Aktivasyon basarisizsa beklenen prompt gelmez ve kayit zaman asimina ugrar.
Hide
Type "unset NO_COLOR; source .venv/bin/activate && export PS1='robo-demo> ' && clear"
Enter
Wait+Line@10s /^robo-demo> *$/
Show

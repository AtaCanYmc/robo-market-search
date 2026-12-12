# Mock LLM ile proje -> BOM -> uyumluluk -> canli arama -> alisveris raporu.
# Calistirma: vhs docs/demos/agent.tape (depo kokunden).
# Mock yalnizca LLM cagrisini degistirir; magaza aramalari ag kullanir.
# Kayitli config gosterilmez veya degistirilmez; --provider acikca secilir.
Output docs/demos/agent.gif
Source docs/demos/common.tape

# Sahne 1: gercek ajan secenekleri; anahtar kaydetme/gosterme komutu yoktur.
Type "robo-agent run --help"
Enter
Wait+Line@10s /^robo-demo> *$/
Sleep 3s

# Sahne 2: mock LLM ciktisi ornek veridir; canli arama ayri asamadir.
# --no-cache ile arama servisi onbellegi kapatilir.
Ctrl+L
Type "robo-agent run 'ESP32 ile sicaklik takip cihazi' --provider mock --no-cache"
Enter
Wait+Line@600s /^robo-demo> *$/
Sleep 5s

# Uzun raporun BOM ve uyumluluk kisimlarini terminal gecmisinden goster.
ScrollUp 12
Sleep 4s
ScrollDown 12
Sleep 4s

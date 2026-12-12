# Cevrimdisi tanitim: surum, temel CLI ve sepet secenekleri.
# Calistirma: vhs docs/demos/overview.tape (depo kokunden).
# Store client olusturmaz, API anahtari veya marketplace erisimi gerekmez.
Output docs/demos/overview.gif
Source docs/demos/common.tape

# Sahne 1: kurulu surum ve desteklenen magazalar.
Type "robo-search version"
Enter
Wait+Line@10s /^robo-demo> *$/
Sleep 2s

# Sahne 2: arama, stok filtresi ve cikti bicimlerinin gercek yardim ciktisi.
Ctrl+L
Type "robo-search search --help"
Enter
Wait+Line@10s /^robo-demo> *$/
Sleep 3s

# Sahne 3: sepet girdileri ve kargo esigi secenekleri.
Ctrl+L
Type "robo-search cart --help"
Enter
Wait+Line@10s /^robo-demo> *$/
Sleep 3s

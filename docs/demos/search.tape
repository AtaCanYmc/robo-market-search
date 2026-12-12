# Canli magazalarda CLI aramasi: tablo, stok filtresi ve Markdown cikti.
# Calistirma: vhs docs/demos/search.tape (depo kokunden).
# Fiyatlar ve stok kayit anindaki gozlemdir; sonuclar onbellekten gelebilir.
Output docs/demos/search.gif
Source docs/demos/common.tape

# Sahne 1: alti magazada sinirli aday sayisiyla paralel arama.
Type "robo-search 'ESP32' --limit 2"
Enter
Wait+Line@180s /^robo-demo> *$/
Sleep 4s

# Sahne 2: ayni sorguda stok ve magaza filtresi.
# --store goruntulenen sonuclari filtreler; tek magaza istegi garantisi vermez.
Ctrl+L
Type "robo-search 'ESP32' --limit 2 --stock-only --store robotistan"
Enter
Wait+Line@180s /^robo-demo> *$/
Sleep 4s

# Sahne 3: terminalden rapora aktarilabilecek Markdown tablosu.
Ctrl+L
Type "robo-search 'DHT22' --limit 1 --markdown"
Enter
Wait+Line@180s /^robo-demo> *$/
Sleep 4s

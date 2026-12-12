# Canli sepet: tek magaza ve bolunmus siparis planlarini kargoyla karsilastir.
# Calistirma: vhs docs/demos/cart.tape (depo kokunden).
# Plan, bulunan adaylara baglidir; global optimum garantisi yoktur.
Output docs/demos/cart.gif
Source docs/demos/common.tape

# Sahne 1: uc parca icin magazalarin varsayilan kargo kurallari.
Type "robo-search cart 'ESP32' 'DHT22' 'Jumper' --limit 2"
Enter
Wait+Line@300s /^robo-demo> *$/
Sleep 6s

# Sahne 2: Robotistan kargo ucreti ve ucretsiz kargo esigini birlikte degistir.
# Bunlar demo girdileridir, magazanin guncel tarifesi iddiasi degildir.
# Her iki deger birlikte verilir; eksik override alani CLI'da sifira iner.
Ctrl+L
Type "robo-search cart 'ESP32' 'DHT22' --limit 2 --shipping-robotistan 50 --free-robotistan 1000"
Enter
Wait+Line@300s /^robo-demo> *$/
Sleep 6s

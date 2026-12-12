import { APP_VERSION } from './version';

export type Language = 'tr' | 'en';

export interface Translations {
  // Common / Global
  appName: string;
  appVersion: string;
  appSubtitle: string;
  systemStatus: string;
  systemOnline: string;
  systemOffline: string;
  connecting: string;

  // Nav
  navSearch: string;
  navBatch: string;
  navOptimizer: string;
  navAgent: string;
  navWatchlist: string;
  navProviderHealth: string;
  providerHealthLoading: string;
  providerHealthUnavailable: string;
  providerHealthWindow: string;
  providerHealthNoData: string;
  providerHealthSuccess: string;
  providerHealthLatency: string;
  providerHealthAttempts: string;
  providerHealthSkipped: string;
  providerHealthLast: string;
  providerHealthClosed: string;
  providerHealthOpen: string;
  providerHealthHalfOpen: string;
  providerHealthLastOk: string;
  providerHealthLastFailed: string;
  providerHealthLastSkipped: string;
  watchSave: string;
  watchSaved: string;
  watchError: string;
  watchUnread: string;
  watchEmpty: string;
  watchTarget: string;
  watchSaveTarget: string;
  watchHistory: string;
  watchNotifications: string;
  watchNoNotifications: string;
  watchNoObservations: string;
  watchLastObservation: string;
  watchUnverified: string;
  watchUnknown: string;
  watchRestocked: string;
  watchTargetReached: string;
  watchRead: string;
  watchRemove: string;
  watchRemovePrompt: string;
  watchCancel: string;
  watchDate: string;
  altOpen: string;
  altPartCode: string;
  altVoltage: string;
  altCompare: string;
  altUseInCart: string;
  altSelected: string;
  cartOptimizing: string;
  cartDownloadCsv: string;
  altChecking: string;
  altClose: string;
  altReference: string;
  altDatasheet: string;
  altPinout: string;
  altUnknown: string;
  altAmbiguous: string;
  altVoltageMismatch: string;
  altNoMatch: string;
  altError: string;
  altStockFound: string;
  altStockUnknown: string;
  altStockError: string;
  altStockCountUnknown: string;
  altUncertainties: string;
  altBoardSupply: string;
  altLogicThresholds: string;
  altOutputDrive: string;
  altTiming: string;
  altTemperature: string;
  altFootprint: string;

  // Search Tab
  searchTitle: string;
  searchSubtitle: string;
  searchPlaceholder: string;
  execute: string;
  quickIndex: string;
  vendors: string;
  limit: string;
  sort: string;
  priceLowHigh: string;
  priceHighLow: string;
  nameAZ: string;
  inStockOnly: string;
  logStream: string;
  indexResults: string;
  recordsFound: string;
  tableView: string;
  gridView: string;
  export: string;
  noRecords: string;

  // Table Headers
  thPartTitle: string;
  thSupplier: string;
  thStockStatus: string;
  thUnitPrice: string;
  thAction: string;
  inStock: string;
  stockUnknown: string;
  stockPreorder: string;
  outOfStock: string;
  source: string;
  noImage: string;

  // Batch Search Tab
  batchTitle: string;
  batchSubtitle: string;
  batchPlaceholder: string;
  queueMpn: string;
  limitPerVendor: string;
  executeBatch: string;
  queryTarget: string;

  // Cart Optimizer Tab
  cartTitle: string;
  cartQuantity: string;
  cartRemoveLine: string;
  bomImport: string;
  bomFormats: string;
  bomNameColumn: string;
  bomQuantityColumn: string;
  bomChooseColumn: string;
  bomOnePerRow: string;
  bomSameColumn: string;
  bomPreview: string;
  bomProjects: string;
  bomProjectName: string;
  bomProjectCreate: string;
  bomProjectActive: string;
  bomProjectSaveVersion: string;
  bomProjectSaved: string;
  bomProjectOpened: string;
  bomProjectError: string;
  bomProjectUnreadable: string;
  bomProjectSavedList: string;
  bomProjectPick: string;
  bomProjectBefore: string;
  bomProjectAfter: string;
  bomProjectOpen: string;
  bomProjectNoDiff: string;
  bomProjectDiff: string;
  inventoryTitle: string;
  inventoryHistory: string;
  inventoryHistoryEmpty: string;
  inventoryHistoryPart: string;
  inventoryHistoryAll: string;
  inventoryHistoryReference: string;
  inventoryHistoryBefore: string;
  inventoryHistoryAfter: string;
  inventoryHistoryManual: string;
  inventoryHistoryReceived: string;
  inventoryHistoryReturned: string;
  inventoryHistoryMore: string;
  inventoryHistoryFrom: string;
  inventoryHistoryTo: string;
  inventoryHistoryDownload: string;
  inventoryHistoryBadRange: string;
  inventoryHistoryNoMatches: string;
  deliveriesTitle: string;
  deliveryReference: string;
  deliveryRegister: string;
  deliveryRegistered: string;
  deliveryDuplicate: string;
  deliveryConfirm: string;
  deliveryAction: string;
  deliveryCancelLine: string;
  deliveryReturnLine: string;
  deliveryCancelReference: string;
  deliveryReturnReference: string;
  deliveryCancelQuantity: string;
  deliveryReturnQuantity: string;
  deliveryCancelledQuantity: string;
  deliveryReturnedQuantity: string;
  deliveryCancelled: string;
  deliveryReturned: string;
  deliveryAlreadyAdjusted: string;
  deliveryExceedsReturnable: string;
  deliveryInsufficientInventory: string;
  deliveryClosed: string;
  deliveryOrdered: string;
  deliveryReceivedQuantity: string;
  deliveryRemaining: string;
  deliveryReceiptReference: string;
  deliveryIncomingQuantity: string;
  deliveryExceedsRemaining: string;
  deliveryReceived: string;
  deliveryAlreadyReceived: string;
  deliveryDone: string;
  deliveryEmpty: string;
  deliveryError: string;
  deliveryLockUnavailable: string;
  inventoryName: string;
  inventoryOnHand: string;
  inventorySave: string;
  inventorySaved: string;
  inventoryEmpty: string;
  inventoryError: string;
  inventoryAlternativeWholeLine: string;
  inventoryEdit: string;
  inventoryRemove: string;
  inventoryUsed: string;
  inventoryToBuy: string;
  inventoryFullyCovered: string;
  bomProjectChange: string;
  bomProjectAdded: string;
  bomProjectRemoved: string;
  bomProjectChanged: string;
  bomProjectMoved: string;
  bomReplaceCart: string;
  bomImported: string;
  bomRow: string;
  bomEmpty: string;
  bomFormatError: string;
  bomReadError: string;
  bomSizeError: string;
  bomTooMany: string;
  bomBadName: string;
  bomBadQuantity: string;
  cartFreeShipping: string;
  cartShippingFee: string;
  cartSubtotal: string;
  cartUnitPrice: string;
  cartStockUnknown: string;
  cartIncomplete: string;
  cartError: string;
  cartShippingError: string;
  cartSubtitle: string;
  freightTitle: string;
  reset: string;
  editThresholds: string;
  hideSettings: string;
  activeConstraints: string;
  manifestTitle: string;
  addMpnPlaceholder: string;
  add: string;
  optimizeCart: string;
  optimizationSummary: string;
  optimalCost: string;
  freightEvaluated: string;
  freightEvaluatedDesc: string;
  optimizerPrompt: string;

  // Agent Tab
  agentTitle: string;
  agentSubtitle: string;
  byokTitle: string;
  saved: string;
  keyRequired: string;
  encryptedNotice: string;
  clear: string;
  projectSpec: string;
  projectSpecPlaceholder: string;
  projectDomain: string;
  runAudit: string;
  auditLogs: string;
  auditCompleted: string;
  tabBom: string;
  tabRequirements: string;
  tabCompatibility: string;
  tabCart: string;
  tabReport: string;
  rawJson: string;

  // Footer
  footerCopyright: string;
  footerDocs: string;
  footerGithub: string;

  // Server Status Modal
  serverModalTitle: string;
  serverModalSubtitle: string;
  serverModalConnecting: string;
  serverModalConnected: string;
  serverModalAttempt: string;
  serverModalHintCloud: string;
  serverModalHintLocal: string;
  serverModalRetryNow: string;
  serverModalDismiss: string;
  serverModalReopenTooltip: string;

  // Desktop App UI
  desktopViews: string;
  desktopStores: string;
  desktopShortcuts: string;
  sidebarCollapse: string;
  sidebarExpand: string;
  quickSearchPlaceholder: string;
  connectedLocalApi: string;
}

export const translations: Record<Language, Translations> = {
  tr: {
    // Common / Global
    appName: "Robo Market Search",
    appVersion: APP_VERSION,
    appSubtitle: "Türkiye Elektronik & Robotik Parça Arama Motoru",
    systemStatus: "SİSTEM:",
    systemOnline: "ÇEVRİMİÇİ",
    systemOffline: "ÇEVRİMDİŞİ",
    connecting: "BAĞLANIYOR...",

    // Nav
    navSearch: "Parça Arama",
    navBatch: "Toplu Arama",
    navOptimizer: "Sepet Optimizasyonu",
    navAgent: "Donanım Ajanı",
    navWatchlist: "Takip Listesi",
    navProviderHealth: "Mağaza Sağlığı",
    providerHealthLoading: "Mağaza ölçümleri yükleniyor…",
    providerHealthUnavailable: "Ölçümler alınamadı. Panel yeniden deneyecek.",
    providerHealthWindow: "Mağaza başına son 100 olay. Panel 5 saniyede bir güncellenir.",
    providerHealthNoData: "Henüz arama ölçümü yok",
    providerHealthSuccess: "Başarı oranı",
    providerHealthLatency: "Ortalama gecikme",
    providerHealthAttempts: "Arama",
    providerHealthSkipped: "Atlanan",
    providerHealthLast: "Son deneme",
    providerHealthClosed: "Devre kapalı",
    providerHealthOpen: "Devre açık",
    providerHealthHalfOpen: "Devre sınamada",
    providerHealthLastOk: "Son arama başarılı",
    providerHealthLastFailed: "Son arama başarısız",
    providerHealthLastSkipped: "Son arama atlandı",
    watchSave: "Teklifi takip et",
    watchSaved: "Teklif kaydedildi",
    watchError: "Takip işlemi tamamlanamadı. Tekrar deneyin.",
    watchUnread: "Okunmamış takip bildirimi",
    watchEmpty: "Takip listesi boş. Parça aramasında zil düğmesiyle bir teklif kaydedin.",
    watchTarget: "Hedef fiyat (TL)",
    watchSaveTarget: "Hedefi kaydet",
    watchHistory: "Fiyat ve stok geçmişi",
    watchNotifications: "Bildirimler",
    watchNoNotifications: "Henüz bildirim yok.",
    watchNoObservations: "Henüz doğrulanmış gözlem yok.",
    watchLastObservation: "Son doğrulama",
    watchUnverified: "Son kontrolde yeni veri doğrulanamadı.",
    watchUnknown: "Bilinmiyor",
    watchRestocked: "Yeniden stokta",
    watchTargetReached: "Hedef fiyata düştü",
    watchRead: "Okundu olarak işaretle",
    watchRemove: "Takipten çıkar",
    watchRemovePrompt: "Bu teklifin geçmişi ve bildirimleri silinecek.",
    watchCancel: "Vazgeç",
    watchDate: "Tarih",
    altOpen: "Alternatifleri incele",
    altPartCode: "Üretici parça numarası (MPN)",
    altVoltage: "Devre beslemesi (V, isteğe bağlı)",
    altCompare: "Karşılaştır",
    altUseInCart: "Bu alternatifle değiştir",
    altSelected: "Seçilen alternatif",
    cartOptimizing: "Sepet hesaplanıyor…",
    cartDownloadCsv: "Sepeti CSV indir",
    altChecking: "Mağaza teklifleri kontrol ediliyor…",
    altClose: "Kapat",
    altReference: "Referans parça",
    altDatasheet: "Üretici veri sayfası",
    altPinout: "Pin işlevleri",
    altUnknown: "Parça katalogda yok. Üretici kodunu paket son ekiyle birlikte girin.",
    altAmbiguous: "Parça kodu veya paket bilgisi belirsiz. Tek bir üretici kodu girin.",
    altVoltageMismatch: "Girilen gerilim referans parçanın önerilen besleme aralığı dışında.",
    altNoMatch: "Bu koşulları karşılayan katalog alternatifi bulunamadı.",
    altError: "Karşılaştırma yüklenemedi. Tekrar deneyin.",
    altStockFound: "Stokta olduğu doğrulanan teklifler",
    altStockUnknown: "Mağazalarda bu parça kodu için stok doğrulanamadı.",
    altStockError: "Mağaza sorgusu tamamlanamadı.",
    altStockCountUnknown: "Stok adedi belirtilmemiş",
    altUncertainties: "Devrenizde doğrulanması gerekenler",
    altBoardSupply: "Devre beslemesi belirtilmedi. Öneriler referansın tam besleme aralığını kapsıyor.",
    altLogicThresholds: "Giriş eşikleri ve histerezis",
    altOutputDrive: "Çıkış akımı ve yük",
    altTiming: "Zamanlama ve frekans",
    altTemperature: "Çalışma sıcaklığı",
    altFootprint: "PCB ayak izi ve mekanik toleranslar",

    // Search Tab
    searchTitle: "Elektronik Parça Arama",
    searchSubtitle: "Robotistan, Robolink, Robo90, Direnç.net, Özdisan ve Motorobit mağazalarında eşzamanlı canlı arama.",
    searchPlaceholder: "Parça adı veya kod girin (örn. ESP32, STM32, 5V Röle, OLED ekran)...",
    execute: "Ara",
    quickIndex: "Hızlı Arama:",
    vendors: "Mağazalar:",
    limit: "Limit:",
    sort: "Sıralama:",
    priceLowHigh: "Fiyat: En Düşük",
    priceHighLow: "Fiyat: En Yüksek",
    nameAZ: "İsim: A ➔ Z",
    inStockOnly: "Sadece Stoktakiler",
    logStream: "İşlem Günlüğü:",
    indexResults: "Arama Sonuçları",
    recordsFound: "ürün bulundu",
    tableView: "Tablo",
    gridView: "Kartlar",
    export: "Dışa Aktar",
    noRecords: "Arama kriterlerine uygun ürün bulunamadı.",

    // Table Headers
    thPartTitle: "Ürün Adı",
    thSupplier: "Mağaza",
    thStockStatus: "Stok Durumu",
    thUnitPrice: "Birim Fiyat",
    thAction: "İşlem",
    inStock: "Stokta Var",
    stockUnknown: "Stok doğrulanmadı",
    stockPreorder: "Ön sipariş",
    outOfStock: "Stokta Yok",
    source: "Mağazaya Git",
    noImage: "Görsel Yok",

    // Batch Search Tab
    batchTitle: "Toplu Parça Arama",
    batchSubtitle: "Birden fazla parçayı aynı anda tüm mağazalarda paralel aratın.",
    batchPlaceholder: "Parça adı veya kodu ekleyin (örn. LM2596, ESP32-WROOM)...",
    queueMpn: "Ekle",
    limitPerVendor: "Mağaza Başına Limit:",
    executeBatch: "Toplu Arama Yap",
    queryTarget: "Aranan Parça:",

    // Cart Optimizer Tab
    cartTitle: "Sepet & Kargo Optimizasyonu",
    cartQuantity: "Adet",
    cartRemoveLine: "Satırı sil",
    bomImport: "CSV veya KiCad BOM içe aktar",
    bomFormats: "UTF-8 CSV, TSV veya KiCad BOM XML. En fazla 50 satır, 1 MB.",
    bomNameColumn: "Parça adı sütunu",
    bomQuantityColumn: "Adet sütunu",
    bomChooseColumn: "Sütun seçin",
    bomOnePerRow: "Her satır için 1 adet",
    bomSameColumn: "Parça adı ve adet için ayrı sütunlar seçin.",
    bomPreview: "Sepet önizlemesi",
    bomProjects: "BOM projeleri",
    bomProjectName: "Proje adı",
    bomProjectCreate: "Yeni proje kaydet",
    bomProjectActive: "Açık proje",
    bomProjectSaveVersion: "Yeni sürüm kaydet",
    bomProjectSaved: "BOM sürümü kaydedildi.",
    bomProjectOpened: "Sürüm sepete yüklendi.",
    bomProjectError: "Proje kaydı okunamadı veya yazılamadı.",
    bomProjectUnreadable: "Bazı sürümler okunamadı. Geçerli sürümler listeleniyor.",
    bomProjectSavedList: "Kayıtlı proje",
    bomProjectPick: "Proje seçin",
    bomProjectBefore: "Önceki sürüm",
    bomProjectAfter: "Karşılaştırılan sürüm",
    bomProjectOpen: "Sepeti bu sürümle değiştir",
    bomProjectNoDiff: "Bu sürümler arasında satır farkı yok.",
    bomProjectDiff: "Sürüm farkları",
    inventoryTitle: "Parça envanteri",
    inventoryHistory: "Envanter hareket geçmişi",
    inventoryHistoryEmpty: "Henüz envanter hareketi yok.",
    inventoryHistoryPart: "Parça",
    inventoryHistoryAll: "Tüm parçalar",
    inventoryHistoryReference: "İşlem referansı",
    inventoryHistoryBefore: "Önceki adet",
    inventoryHistoryAfter: "Yeni adet",
    inventoryHistoryManual: "Manuel stok değişikliği",
    inventoryHistoryReceived: "Teslimat",
    inventoryHistoryReturned: "İade",
    inventoryHistoryMore: "Daha fazla hareket göster",
    inventoryHistoryFrom: "Başlangıç tarihi",
    inventoryHistoryTo: "Bitiş tarihi",
    inventoryHistoryDownload: "Hareketleri CSV indir",
    inventoryHistoryBadRange: "Geçerli bir tarih aralığı seçin. Başlangıç tarihi bitiş tarihinden sonra olamaz.",
    inventoryHistoryNoMatches: "Bu filtrelere uyan hareket yok.",
    deliveriesTitle: "Sipariş teslimatları",
    deliveryReference: "Mağaza sipariş numarası",
    deliveryRegister: "Siparişi kaydet",
    deliveryRegistered: "Sipariş kaydedildi. Teslim alınca onaylayın.",
    deliveryDuplicate: "Bu mağaza siparişi zaten kayıtlı.",
    deliveryConfirm: "Teslim aldım",
    deliveryAction: "İşlem",
    deliveryCancelLine: "Bekleyen adedi iptal et",
    deliveryReturnLine: "İade kaydet",
    deliveryCancelReference: "İptal referansı",
    deliveryReturnReference: "İade referansı",
    deliveryCancelQuantity: "İptal edilen adet",
    deliveryReturnQuantity: "İade edilen adet",
    deliveryCancelledQuantity: "İptal edilen",
    deliveryReturnedQuantity: "İade edilen",
    deliveryCancelled: "Bekleyen adet iptal edildi.",
    deliveryReturned: "İade edilen adet envanterden düşüldü.",
    deliveryAlreadyAdjusted: "Bu işlem referansı bu satır için zaten işlendi.",
    deliveryExceedsReturnable: "İade adedi, bu satırda iade edilebilir miktarı aşıyor.",
    deliveryInsufficientInventory: "Envanterde iade edilecek kadar parça yok.",
    deliveryClosed: "Bekleyen adet kalmadı.",
    deliveryOrdered: "Sipariş edilen",
    deliveryReceivedQuantity: "Teslim alınan",
    deliveryRemaining: "Kalan",
    deliveryReceiptReference: "İrsaliye veya paket numarası",
    deliveryIncomingQuantity: "Gelen adet",
    deliveryExceedsRemaining: "Girilen adet bekleyen miktarı aşıyor.",
    deliveryReceived: "Teslimat envantere eklendi.",
    deliveryAlreadyReceived: "Bu paket bu sipariş satırına daha önce işlendi.",
    deliveryDone: "Teslim alındı",
    deliveryEmpty: "Kayıtlı sipariş yok.",
    deliveryError: "Sipariş veya teslimat kaydedilemedi. Envanter değişmedi.",
    deliveryLockUnavailable: "Teslimat kaydı için HTTPS veya localhost ve Web Locks destekleyen bir tarayıcı gerekir.",
    inventoryName: "Envanter parça adı veya kodu",
    inventoryOnHand: "Eldeki adet",
    inventorySave: "Envantere kaydet",
    inventorySaved: "Envanter güncellendi.",
    inventoryEmpty: "Henüz envanter kaydı yok.",
    inventoryError: "Envanter okunamadı veya kaydedilemedi. Hesaplama ekranda görünen adetleri kullanır.",
    inventoryAlternativeWholeLine: "Alternatif seçimi BOM satırının tamamını değiştirir.",
    inventoryEdit: "Adedi düzenle",
    inventoryRemove: "Envanterden çıkar",
    inventoryUsed: "Envanterden",
    inventoryToBuy: "Satın alınacak",
    inventoryFullyCovered: "BOM’un tamamı envanterde karşılanıyor. Satın alınacak parça yok.",
    bomProjectChange: "Değişiklik",
    bomProjectAdded: "Eklendi",
    bomProjectRemoved: "Çıkarıldı",
    bomProjectChanged: "Değişti",
    bomProjectMoved: "Taşındı",
    bomReplaceCart: "Sepeti bu listeyle değiştir",
    bomImported: "satır sepete aktarıldı.",
    bomRow: "Satır",
    bomEmpty: "Dosyada aktarılacak parça satırı bulunamadı.",
    bomFormatError: "Dosya biçimi geçersiz. Sütunları veya KiCad XML yapısını kontrol edin.",
    bomReadError: "Dosya okunamadı. UTF-8 olarak dışa aktarın.",
    bomSizeError: "Dosya boyutu 1 MB sınırını aşıyor.",
    bomTooMany: "Sepet en fazla 50 satır alır. Dosyayı bölüp yeniden seçin.",
    bomBadName: "Parça adı 1–200 karakter olmalı.",
    bomBadQuantity: "Adet 1 ile 1.000.000 arasında tam sayı olmalı.",
    cartFreeShipping: "Ücretsiz kargo eşiği",
    cartShippingFee: "Kargo ücreti",
    cartSubtotal: "Ara toplam",
    cartUnitPrice: "Birim fiyat",
    cartStockUnknown: "Stok adedi mağaza tarafından bildirilmedi.",
    cartIncomplete: "Tüm satırları karşılayan sepet bulunamadı.",
    cartError: "Sepet hesaplanamadı. Tekrar deneyin.",
    cartShippingError: "Varsayılan kargo kuralları görüntülenemedi. Kaydedilen ayarlar hesaplamada uygulanır.",
    cartSubtitle: "Mağazaların ücretsiz kargo limitlerini analiz ederek en ucuz sepet kombinasyonunu bulun.",
    freightTitle: "Ücretsiz Kargo Limitleri & Ayarları",
    reset: "Sıfırla",
    editThresholds: "Limitleri Düzenle",
    hideSettings: "Ayarları Gizle",
    activeConstraints: "Aktif Limitler:",
    manifestTitle: "Alınacak Malzeme Listesi",
    addMpnPlaceholder: "Parça adı veya kodu girin...",
    add: "Ekle",
    optimizeCart: "Sepeti Optimize Et",
    optimizationSummary: "Optimizasyon Özeti",
    optimalCost: "Toplam Maliyet (Kargo Dahil)",
    freightEvaluated: "Kargo Limitleri:",
    freightEvaluatedDesc: "Sepetiniz ücretsiz kargo eşiklerine göre optimize edildi.",
    optimizerPrompt: "Sol taraftan listenize parça ekleyin ve 'Sepeti Optimize Et' butonuna tıklayın.",

    // Agent Tab
    agentTitle: "Yapay Zeka Donanım Ajanı",
    agentSubtitle: "Projenizi tarif edin; parça listesi, uyumluluk kontrolü ve sepet optimizasyonunu otomatik tamamlasın.",
    byokTitle: "API Anahtarı (BYOK)",
    saved: "KAYDEDİLDİ",
    keyRequired: "ANAHTAR GEREKLİ",
    encryptedNotice: "Tarayıcınızda güvenle saklanır",
    clear: "Temizle",
    projectSpec: "Proje Tanımı & İhtiyaçlar:",
    projectSpecPlaceholder: "Örn: ESP32 ve 4 kanallı röle kartı kullanan, Wi-Fi üzerinden kontrol edilen akıllı priz sistemi...",
    projectDomain: "Proje Alanı:",
    runAudit: "Projeyi Analiz Et",
    auditLogs: "Ajan Çalışma Günlüğü:",
    auditCompleted: "Analiz Tamamlandı",
    tabBom: "Malzeme Listesi (BOM)",
    tabRequirements: "Proje Kapsamı & İhtiyaçlar",
    tabCompatibility: "Donanım Uyumluluğu",
    tabCart: "Sepet Dağılımı",
    tabReport: "Özet Rapor",
    rawJson: "Ham JSON Yanıtı",

    // Footer
    footerCopyright: "Robo Market Search: Türkiye Elektronik & Robotik Parça Arama Platformu",
    footerDocs: "REST API Dökümantasyonu",
    footerGithub: "GitHub Kaynak Kodu",

    // Server Status Modal
    serverModalTitle: "Sunucuya Bağlanılıyor...",
    serverModalSubtitle: "API sunucusu başlatılıyor veya uyku modundan uyanıyor. Bağlantı kurulana kadar bekleniyor.",
    serverModalConnecting: "Sunucu Sağlığı Kontrol Ediliyor...",
    serverModalConnected: "Bağlantı Kuruldu! Sunucu aktif ve hazır.",
    serverModalAttempt: "Bağlantı Denemesi",
    serverModalHintCloud: "Masaüstü veya yerel backend servisi (http://127.0.0.1:8000) kontrol ediliyor.",
    serverModalHintLocal: "Yerel geliştirme yapıyorsanız terminalde 'make run-api' veya 'robo-api' komutunu çalıştırın.",
    serverModalRetryNow: "Şimdi Yeniden Dene",
    serverModalDismiss: "Arka Planda Bekle",
    serverModalReopenTooltip: "Sunucu bağlantı durumunu görüntüle",

    // Desktop App UI
    desktopViews: "GÖRÜNÜMLER",
    desktopStores: "MAĞAZALAR",
    desktopShortcuts: "Kısayollar",
    sidebarCollapse: "Kenar Çubuğunu Daralt (⌘B)",
    sidebarExpand: "Kenar Çubuğunu Genişlet (⌘B)",
    quickSearchPlaceholder: "Hızlı parça ara... (⌘K)",
    connectedLocalApi: "Yerel API Servisi",
  },
  en: {
    // Common / Global
    appName: "Robo Market Search",
    appVersion: APP_VERSION,
    appSubtitle: "Turkish Electronics & Robotics Sourcing Engine",
    systemStatus: "SYSTEM:",
    systemOnline: "ONLINE",
    systemOffline: "OFFLINE",
    connecting: "CONNECTING...",

    // Nav
    navSearch: "Live Search",
    navBatch: "Batch Search",
    navOptimizer: "Cart Optimizer",
    navAgent: "Hardware Agent",
    navWatchlist: "Watchlist",
    navProviderHealth: "Store Health",
    providerHealthLoading: "Loading store metrics…",
    providerHealthUnavailable: "Could not load metrics. The panel will retry.",
    providerHealthWindow: "Latest 100 events per store. The panel updates every 5 seconds.",
    providerHealthNoData: "No search measurements yet",
    providerHealthSuccess: "Success rate",
    providerHealthLatency: "Average latency",
    providerHealthAttempts: "Searches",
    providerHealthSkipped: "Skipped",
    providerHealthLast: "Last attempt",
    providerHealthClosed: "Circuit closed",
    providerHealthOpen: "Circuit open",
    providerHealthHalfOpen: "Circuit half-open",
    providerHealthLastOk: "Last search succeeded",
    providerHealthLastFailed: "Last search failed",
    providerHealthLastSkipped: "Last search skipped",
    watchSave: "Track offer",
    watchSaved: "Offer saved",
    watchError: "The watchlist action failed. Try again.",
    watchUnread: "Unread watchlist notifications",
    watchEmpty: "Your watchlist is empty. Use the bell in search results to save an offer.",
    watchTarget: "Target price (TRY)",
    watchSaveTarget: "Save target",
    watchHistory: "Price and stock history",
    watchNotifications: "Notifications",
    watchNoNotifications: "No notifications yet.",
    watchNoObservations: "No confirmed observations yet.",
    watchLastObservation: "Last verified",
    watchUnverified: "The latest check could not verify new data.",
    watchUnknown: "Unknown",
    watchRestocked: "Back in stock",
    watchTargetReached: "Target price reached",
    watchRead: "Mark as read",
    watchRemove: "Stop tracking",
    watchRemovePrompt: "This offer’s history and notifications will be deleted.",
    watchCancel: "Cancel",
    watchDate: "Date",
    altOpen: "Review alternatives",
    altPartCode: "Manufacturer part number (MPN)",
    altVoltage: "Circuit supply (V, optional)",
    altCompare: "Compare",
    altUseInCart: "Replace with this alternative",
    altSelected: "Selected alternative",
    cartOptimizing: "Calculating cart…",
    cartDownloadCsv: "Download cart CSV",
    altChecking: "Checking store offers…",
    altClose: "Close",
    altReference: "Reference part",
    altDatasheet: "Manufacturer datasheet",
    altPinout: "Pin functions",
    altUnknown: "Part is outside the catalog. Enter the manufacturer part number including its package suffix.",
    altAmbiguous: "The part number or package is ambiguous. Enter one manufacturer part number.",
    altVoltageMismatch: "The entered voltage is outside the reference part’s recommended supply range.",
    altNoMatch: "No catalog alternative meets these conditions.",
    altError: "Could not load the comparison. Try again.",
    altStockFound: "Offers confirmed in stock",
    altStockUnknown: "Store stock could not be verified for this part number.",
    altStockError: "The store lookup did not complete.",
    altStockCountUnknown: "Stock quantity unspecified",
    altUncertainties: "Checks for your circuit",
    altBoardSupply: "Circuit supply was not specified. Candidates cover the reference’s full recommended supply range.",
    altLogicThresholds: "Input thresholds and hysteresis",
    altOutputDrive: "Output drive and load",
    altTiming: "Timing and frequency",
    altTemperature: "Operating temperature",
    altFootprint: "PCB footprint and mechanical tolerances",

    // Search Tab
    searchTitle: "Electronic Component Search",
    searchSubtitle: "Search live across Robotistan, Robolink, Robo90, Direnç.net, Özdisan, and Motorobit in parallel.",
    searchPlaceholder: "Search by component name or part number (e.g. ESP32, STM32, 5V Relay)...",
    execute: "Search",
    quickIndex: "Quick Search:",
    vendors: "Stores:",
    limit: "Limit:",
    sort: "Sort by:",
    priceLowHigh: "Price: Low to High",
    priceHighLow: "Price: High to Low",
    nameAZ: "Name: A to Z",
    inStockOnly: "In Stock Only",
    logStream: "Activity Log:",
    indexResults: "Search Results",
    recordsFound: "products found",
    tableView: "Table",
    gridView: "Grid",
    export: "Export",
    noRecords: "No matching components found.",

    // Table Headers
    thPartTitle: "Product Title",
    thSupplier: "Store",
    thStockStatus: "Stock Status",
    thUnitPrice: "Unit Price",
    thAction: "Action",
    inStock: "In Stock",
    stockUnknown: "Stock unconfirmed",
    stockPreorder: "Preorder",
    outOfStock: "Out of Stock",
    source: "View Store",
    noImage: "No Image",

    // Batch Search Tab
    batchTitle: "Batch Component Search",
    batchSubtitle: "Search for multiple components across all suppliers simultaneously.",
    batchPlaceholder: "Add part name or number (e.g. LM2596, ESP32-WROOM)...",
    queueMpn: "Add",
    limitPerVendor: "Limit per Store:",
    executeBatch: "Search All",
    queryTarget: "Searched Item:",

    // Cart Optimizer Tab
    cartTitle: "Cart & Shipping Optimizer",
    cartQuantity: "Quantity",
    cartRemoveLine: "Remove line",
    bomImport: "Import CSV or KiCad BOM",
    bomFormats: "UTF-8 CSV, TSV, or KiCad BOM XML. Up to 50 rows and 1 MB.",
    bomNameColumn: "Part name column",
    bomQuantityColumn: "Quantity column",
    bomChooseColumn: "Select a column",
    bomOnePerRow: "One unit per row",
    bomSameColumn: "Select different columns for part names and quantities.",
    bomPreview: "Cart preview",
    bomProjects: "BOM projects",
    bomProjectName: "Project name",
    bomProjectCreate: "Save as new project",
    bomProjectActive: "Open project",
    bomProjectSaveVersion: "Save new version",
    bomProjectSaved: "BOM version saved.",
    bomProjectOpened: "Version loaded into the cart.",
    bomProjectError: "Could not read or save the project.",
    bomProjectUnreadable: "Some versions could not be read. Valid versions are listed.",
    bomProjectSavedList: "Saved project",
    bomProjectPick: "Select a project",
    bomProjectBefore: "From version",
    bomProjectAfter: "To version",
    bomProjectOpen: "Replace cart with this version",
    bomProjectNoDiff: "These versions have no row differences.",
    bomProjectDiff: "Version differences",
    inventoryTitle: "Component inventory",
    inventoryHistory: "Inventory movement history",
    inventoryHistoryEmpty: "No inventory movements yet.",
    inventoryHistoryPart: "Part",
    inventoryHistoryAll: "All parts",
    inventoryHistoryReference: "Operation reference",
    inventoryHistoryBefore: "Previous quantity",
    inventoryHistoryAfter: "New quantity",
    inventoryHistoryManual: "Manual stock change",
    inventoryHistoryReceived: "Delivery receipt",
    inventoryHistoryReturned: "Return",
    inventoryHistoryMore: "Show more movements",
    inventoryHistoryFrom: "Start date",
    inventoryHistoryTo: "End date",
    inventoryHistoryDownload: "Download movements CSV",
    inventoryHistoryBadRange: "Choose a valid date range. The start date must be on or before the end date.",
    inventoryHistoryNoMatches: "No movements match these filters.",
    deliveriesTitle: "Purchase deliveries",
    deliveryReference: "Store order number",
    deliveryRegister: "Save purchase",
    deliveryRegistered: "Purchase saved. Confirm it after delivery.",
    deliveryDuplicate: "This store order is already registered.",
    deliveryConfirm: "Confirm received",
    deliveryAction: "Action",
    deliveryCancelLine: "Cancel pending units",
    deliveryReturnLine: "Record return",
    deliveryCancelReference: "Cancellation reference",
    deliveryReturnReference: "Return reference",
    deliveryCancelQuantity: "Quantity to cancel",
    deliveryReturnQuantity: "Quantity returned",
    deliveryCancelledQuantity: "Cancelled",
    deliveryReturnedQuantity: "Returned",
    deliveryCancelled: "Pending quantity cancelled.",
    deliveryReturned: "Returned quantity deducted from inventory.",
    deliveryAlreadyAdjusted: "This reference was already recorded for this action and order line.",
    deliveryExceedsReturnable: "The return quantity exceeds the returnable amount for this line.",
    deliveryInsufficientInventory: "There are not enough units in inventory for this return.",
    deliveryClosed: "No units are pending.",
    deliveryOrdered: "Ordered",
    deliveryReceivedQuantity: "Received",
    deliveryRemaining: "Remaining",
    deliveryReceiptReference: "Packing slip or parcel number",
    deliveryIncomingQuantity: "Quantity received",
    deliveryExceedsRemaining: "The entered quantity exceeds the amount remaining.",
    deliveryReceived: "Delivery added to inventory.",
    deliveryAlreadyReceived: "This parcel was already recorded for this order line.",
    deliveryDone: "Received",
    deliveryEmpty: "No saved purchases.",
    deliveryError: "Could not save the order or delivery. Inventory did not change.",
    deliveryLockUnavailable: "Delivery tracking requires HTTPS or localhost and a browser with Web Locks.",
    inventoryName: "Inventory part name or code",
    inventoryOnHand: "On-hand quantity",
    inventorySave: "Save inventory entry",
    inventorySaved: "Inventory updated.",
    inventoryEmpty: "No inventory entries yet.",
    inventoryError: "Could not read or save the inventory. The calculation uses the quantities shown.",
    inventoryAlternativeWholeLine: "Choosing an alternative replaces the entire BOM line.",
    inventoryEdit: "Edit quantity",
    inventoryRemove: "Remove from inventory",
    inventoryUsed: "From inventory",
    inventoryToBuy: "To buy",
    inventoryFullyCovered: "Inventory covers the entire BOM. No purchases are needed.",
    bomProjectChange: "Change",
    bomProjectAdded: "Added",
    bomProjectRemoved: "Removed",
    bomProjectChanged: "Changed",
    bomProjectMoved: "Moved",
    bomReplaceCart: "Replace cart with this list",
    bomImported: "rows imported into the cart.",
    bomRow: "Row",
    bomEmpty: "The file contains no part rows to import.",
    bomFormatError: "Invalid file format. Check the columns or the KiCad XML structure.",
    bomReadError: "Could not read the file. Export it as UTF-8.",
    bomSizeError: "The file exceeds the 1 MB limit.",
    bomTooMany: "A cart holds up to 50 rows. Split the file and select it again.",
    bomBadName: "Part names must be 1–200 characters.",
    bomBadQuantity: "Quantity must be a whole number from 1 to 1,000,000.",
    cartFreeShipping: "Free shipping threshold",
    cartShippingFee: "Shipping fee",
    cartSubtotal: "Subtotal",
    cartUnitPrice: "Unit price",
    cartStockUnknown: "The store did not report the stock quantity.",
    cartIncomplete: "No cart covering every line was found.",
    cartError: "Could not calculate the cart. Try again.",
    cartShippingError: "Could not display the default shipping rules. Saved settings still apply.",
    cartSubtitle: "Calculate the cheapest multi-store order combination considering free shipping thresholds.",
    freightTitle: "Free Shipping Thresholds & Settings",
    reset: "Reset",
    editThresholds: "Edit Thresholds",
    hideSettings: "Hide Settings",
    activeConstraints: "Active Limits:",
    manifestTitle: "Component Shopping List",
    addMpnPlaceholder: "Enter part name or number...",
    add: "Add",
    optimizeCart: "Optimize Cart",
    optimizationSummary: "Optimization Summary",
    optimalCost: "Total Order Cost",
    freightEvaluated: "Shipping Thresholds:",
    freightEvaluatedDesc: "Orders evaluated against active free shipping thresholds.",
    optimizerPrompt: "Add items to your list on the left and click 'Optimize Cart'.",

    // Agent Tab
    agentTitle: "AI Hardware Agent",
    agentSubtitle: "Describe your project requirements to automatically generate a BOM, check electrical compatibility, and optimize cart allocation.",
    byokTitle: "API Key Management (BYOK)",
    saved: "SAVED",
    keyRequired: "KEY REQUIRED",
    encryptedNotice: "Stored securely in your browser",
    clear: "Clear",
    projectSpec: "Project Specification & Requirements:",
    projectSpecPlaceholder: "e.g. Design a Wi-Fi enabled smart power outlet using ESP32, 4-channel relay module, and OLED display...",
    projectDomain: "Project Domain:",
    runAudit: "Run Project Audit",
    auditLogs: "Agent Activity Log:",
    auditCompleted: "Audit Completed",
    tabBom: "Bill of Materials (BOM)",
    tabRequirements: "Scope & Constraints",
    tabCompatibility: "Hardware Compatibility",
    tabCart: "Cart Allocation",
    tabReport: "Summary Report",
    rawJson: "Raw JSON Response",

    // Footer
    footerCopyright: "Robo Market Search: Open Source Hardware Sourcing Engine",
    footerDocs: "REST API Swagger Docs",
    footerGithub: "GitHub Repository",

    // Server Status Modal
    serverModalTitle: "Connecting to Backend Server...",
    serverModalSubtitle: "The API server is starting up or waking from sleep. Waiting to establish connection.",
    serverModalConnecting: "Checking Server Health...",
    serverModalConnected: "Connected Successfully! Server is online and active.",
    serverModalAttempt: "Connection Attempt",
    serverModalHintCloud: "Connecting to desktop or local backend service (http://127.0.0.1:8000).",
    serverModalHintLocal: "If testing locally, please ensure the backend is started with 'make run-api' or 'robo-api'.",
    serverModalRetryNow: "Retry Now",
    serverModalDismiss: "Wait in Background",
    serverModalReopenTooltip: "View server connection status",

    // Desktop App UI
    desktopViews: "VIEWS",
    desktopStores: "STORES",
    desktopShortcuts: "Shortcuts",
    sidebarCollapse: "Collapse Sidebar (⌘B)",
    sidebarExpand: "Expand Sidebar (⌘B)",
    quickSearchPlaceholder: "Quick search parts... (⌘K)",
    connectedLocalApi: "Local API Service",
  },
};

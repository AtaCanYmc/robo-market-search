# GitHub Actions

## Pull request doğrulaması

[CI](../.github/workflows/test.yml) `main` hedefli PR’larda ve `main` güncellemelerinde çalışır. Yeni bir commit geldiğinde aynı PR veya dal için devam eden CI çalışması iptal edilir. Lint, standart Python matrisi ve frontend kontrolü bağımsız başlar; PDF/OCR ve provider SDK işleri lint sonrasında çalışır.

| Kontrol | Kapsam |
| --- | --- |
| Lint & Type Check | Python 3.11 ile pre-commit, Ruff, Mypy ve dosya kontrolleri |
| Test (Python 3.10 / 3.11 / 3.12) | Her sürüm için paket içe aktarma kontrolü ve pytest |
| Frontend test & build | Node.js 24 ile temiz `npm ci`, npm/Cargo Tauri uyumluluk kontrolü, plugin katalog/kargo regresyonlarını da içeren `npm test` ve `npm run build` |
| TypeScript SDK (Node 22 / 24) | İzole OpenAPI snapshot ve üretilen tiplerin güncelliği; olumlu/olumsuz tip testleri, HTTP/SSE, fixture FastAPI entegrasyonu ve checkout dışında npm tarball kurulumu |
| PDF and OCR integration | Lint sonrasında Python 3.11, Tesseract ve document/OCR API entegrasyon testleri |
| Store plugin SDK (Python 3.10 / 3.11 / 3.12) | Lint sonrasında çekirdek ve ayrı örnek eklenti wheel'leri; temiz venv ve checkout dışından altı yerleşik sağlayıcının ortak sözleşmesi ile harici entry-point/arama/sepet kontrolü |

Mevcut Python kontrol adları korundu. Birleştirmeyi ön yüz hatalarında da engellemek için ilk başarılı çalışmadan sonra GitHub dal kuralına **Frontend test & build** kontrolünü ekleyin. Dependabot güncellemeleri PR olarak gelmeye devam eder ve CI sonucuyla değerlendirilir. Birleştirme kararı incelemeyi yapan kişiye aittir.

Yerel doğrulama için depo kökünden çalıştırın.

```sh
make check
make test
cd app/frontend
npm ci
npm test
npm run build
```

## Sürüm ve dağıtım

| Akış | Tetikleyici ve çıktı |
| --- | --- |
| [Release Please](../.github/workflows/release-please.yml) | `main` güncellemelerinde hem ana paketin (`v*`) hem de `sdks/typescript` paketinin (`sdk-ts-v*`) sürüm PR'ını yönetir. Yeni Release oluşunca aynı etiketten PyPI, npm (`@robo-market-search/sdk`), GHCR Docker imajı, CLI dosyaları ve Tauri yükleyicileri paralel hazırlanır. |
| [Docker / GHCR yayını](../.github/workflows/docker-publish.yml) | Release Please (`workflow_call`), manuel GitHub Release (`published`) veya Actions sekmesinden elle (`workflow_dispatch`) çalışır; `linux/amd64` ve `linux/arm64` imajlarını `ghcr.io/atacanymc/robo-market-search` adresine semver + `:latest` etiketleriyle yayımlar. |
| [CLI](../.github/workflows/binary-release.yml) ve [Tauri](../.github/workflows/desktop-release.yml) | Release Please doğrudan çağırır. Elle yayımlanan GitHub Release için `published` olayı da çalışır. Tauri manuel çalıştırıldığında `tag` varsayılanı `latest` olur; boş bırakmak da son kararlı uygulama release’ini seçer. Belirli bir mevcut `vX.Y.Z` etiketi girilerek eski bir release yeniden paketlenebilir. CLI akışında mevcut release etiketi girilir. |
| [PyPI elle yayın](../.github/workflows/publish.yml) | Kurtarma veya TestPyPI doğrulaması için Actions sekmesinden hedef ortamı ve derlenecek referansı seçin. Üretim kurtarmasında sürüm etiketini seçin. |
| [TypeScript SDK npm yayını](../.github/workflows/publish-typescript-sdk.yml) | `sdk-ts-v*` etiketlerinde veya elle (`workflow_dispatch`, `dry_run` destekli) çalışır; şema, test ve tarball doğrulaması sonrasında `@robo-market-search/sdk` paketini `npm` ortamından OIDC Trusted Publishing ile yayımlar. |
| [Pages](../.github/workflows/pages.yml) ve [Hugging Face](../.github/workflows/hf-spaces.yml) | Site ve demo dağıtımları kendi tetikleyicileriyle yürür. |
| [Mağaza sağlık kontrolü](../.github/workflows/health_check.yml) | Canlı mağazaları zamanlanmış olarak denetler. PR testleri çevrimdışı çalışır. |

Release Please, GitHub Release ve sürüm etiketini oluşturmak için depo `GITHUB_TOKEN` yetkisini kullanır. Bu token ile oluşturulan Release ayrı `release` çalışmalarını başlatmadığı için CLI, Tauri ve GHCR Docker işleri doğrudan çağrılır. Otomatik PyPI yayını `release-please.yml` ve `pypi` ortamının Trusted Publisher kaydını kullanır. Elle yayın için seçilen ortamda `publish.yml` adına ayrı bir Trusted Publisher kaydı gerekir. Otomatik TypeScript SDK npm yayını `release-please.yml` ve `npm` ortamının Trusted Publisher kaydını kullanır; elle yayın veya `dry_run` için `publish-typescript-sdk.yml` adına ayrı bir Trusted Publisher kaydı gerekir. [GitHub token davranışı](https://docs.github.com/en/actions/concepts/security/github_token)

<!-- explanatory-diagram:start -->

## Açıklayıcı diyagram

Lint, Python matrix and frontend jobs start independently. The live marketplace health workflow is separate.

![CI and release verification](diagrams/ci.svg)

<details>
<summary>Mermaid kaynağı</summary>

```mermaid
flowchart TD
    N0["Push or pull request<br/>main branch workflows"]
    N1["Independent CI jobs<br/>Python lint / pytest / frontend"]
    N0 -->|"RUN CHECKS"| N1
    N2["Merge Conventional Commits<br/>Release Please version PR"]
    N1 -->|"REVIEW"| N2
    N3["Merge the release PR<br/>tag + PyPI + CLI + desktop"]
    N2 -->|"PUBLISH"| N3
```

</details>

[Bağımsız HTML diyagramı](diagrams/ci.html)
<!-- explanatory-diagram:end -->

### Masaüstü release hedefi

Tauri akışı `release: published`, Release Please reusable çağrısı ve manuel `workflow_dispatch` ile çalışır. `GITHUB_TOKEN` ile oluşturulan release olayının yeni akış tetiklememesi nedeniyle Release Please doğrudan çağrısı korunur. `sdk-ts-*` SDK release’leri masaüstü build başlatmaz; global GitHub latest SDK ise manuel seçim son yayımlanan kararlı uygulama release’ine döner.

`scripts/resolve-desktop-release.mjs` mevcut yayımlanmış release’i bir kez çözer. Üç platform aynı tag’den checkout yapar ve Tauri action’a aynı `releaseId` verilir: yükleyiciler her zaman o release’in Assets alanına eklenir. Yeni veya taslak release oluşturulmaz, workflow artifact yüklemesi kapalıdır. Açıkça seçilen yayımlanmış prerelease desteklenir; varsayılan seçim prerelease içermez. Release bulunamazsa build başlamadan hata verilir. Release/platform bazında eşzamanlı upload engellenir.

Manuel yeniden build, seçilen etiketin kaynaklarını kullanır. Eski etiketteki bozuk bağımlılıkları ana dalda düzeltmek etiketi değiştirmez; böyle bir durumda düzeltmeyi içeren yeni release gerekir. Resolver testleri frontend CI içinde `node --test tests/desktop-release.test.mjs` komutunun repo köküne göre karşılığıyla çalışır.

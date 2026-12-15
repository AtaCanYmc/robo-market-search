"""
CLI interface for robo_market_agent.
Allows users to run AI hardware project planning and shopping optimization directly from terminal.
Provides configuration management to save LLM API keys locally.
"""

import json
import logging
import os
from pathlib import Path
import sys
from typing import Dict, Optional, cast

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
import typer

from robo_market_agent import RoboMarketAgent
from robo_market_agent.checkpoints import CheckpointError
from robo_market_agent.credentials import (
    KNOWN_PROVIDERS,
    CredentialStore,
    SecretRedactingFilter,
    default_credential_store,
    migrate_legacy_config,
    redact_secrets,
)
from robo_market_agent.providers import (
    AnthropicProvider,
    DeepSeekProvider,
    GeminiProvider,
    GroqProvider,
    MockLLMProvider,
    OllamaProvider,
    OpenAIProvider,
)
from robo_market_service import SearchService

CONFIG_DIR = Path.home() / ".config" / "robo-market-agent"
CONFIG_FILE = CONFIG_DIR / "config.json"

app = typer.Typer(
    name="robo-agent",
    help="AI Hardware Agent - Understands project requirements, generates BOMs, checks compatibility, and optimizes shopping cart.",
)
console = Console()


def _get_credential_store() -> CredentialStore:
    return default_credential_store(CONFIG_DIR)


def _load_config() -> Dict[str, str]:
    store = _get_credential_store()
    migrate_legacy_config(CONFIG_FILE, store)
    if not CONFIG_FILE.exists():
        return {}
    try:
        data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return cast("Dict[str, str]", data)
        return {}
    except Exception:
        return {}


def _save_config(config: Dict[str, str]) -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(json.dumps(config, indent=2), encoding="utf-8")


def _get_api_key(provider_name: str, passed_key: str) -> str:
    if passed_key:
        return passed_key

    # Check env vars
    env_map = {
        "openai": "OPENAI_API_KEY",
        "anthropic": "ANTHROPIC_API_KEY",
        "gemini": "GEMINI_API_KEY",
        "groq": "GROQ_API_KEY",
        "deepseek": "DEEPSEEK_API_KEY",
    }
    env_var = env_map.get(provider_name.lower())
    if env_var and os.getenv(env_var):
        return os.getenv(env_var, "")

    # Check OS credential store (migrating any legacy plaintext keys first)
    store = _get_credential_store()
    migrate_legacy_config(CONFIG_FILE, store)
    key_name = f"{provider_name.lower()}_api_key"
    return store.get_secret(key_name) or ""


def _get_provider(
    provider_name: str,
    api_key: str,
    model_name: Optional[str],
    base_url: Optional[str] = None,
):
    p_name = provider_name.lower().strip()
    resolved_key = _get_api_key(p_name, api_key)
    config = _load_config()

    resolved_base_url = base_url or os.getenv("OPENAI_BASE_URL") or config.get(f"{p_name}_base_url")
    resolved_model = model_name or os.getenv("OPENAI_MODEL") or config.get(f"{p_name}_model")

    if p_name not in ("mock", "ollama") and not resolved_key:
        console.print(f"[bold red]Hata:[/bold red] '{provider_name}' sağlayıcısı için API key bulunamadı!")
        console.print(
            f"[yellow]İpucu:[/bold yellow] 'robo-agent config set --provider {p_name} --api-key SIZIN_KEYINIZ' komutuyla hafızaya kaydedebilirsiniz."
        )
        sys.exit(1)

    if p_name == "openai":
        return OpenAIProvider(
            api_key=resolved_key,
            model_name=resolved_model or "gpt-4o",
            base_url=resolved_base_url,
        )
    elif p_name == "anthropic":
        return AnthropicProvider(api_key=resolved_key, model_name=resolved_model or "claude-3-5-sonnet-20241022")
    elif p_name == "gemini":
        return GeminiProvider(api_key=resolved_key, model_name=resolved_model or "gemini-2.5-flash")
    elif p_name == "groq":
        return GroqProvider(api_key=resolved_key, model_name=resolved_model or "llama-3.3-70b-versatile")
    elif p_name == "deepseek":
        return DeepSeekProvider(
            api_key=resolved_key,
            model_name=resolved_model or "deepseek-chat",
            base_url=resolved_base_url or "https://api.deepseek.com",
        )
    elif p_name == "ollama":
        return OllamaProvider(
            host=resolved_base_url or resolved_key or "http://localhost:11434", model_name=resolved_model or "llama3.1"
        )
    elif p_name == "mock":
        return MockLLMProvider()
    else:
        console.print(
            f"[bold red]Hata:[/bold red] Desteklenmeyen LLM sağlayıcısı '{provider_name}'. (openai, anthropic, gemini, groq, deepseek, ollama, mock)"
        )
        sys.exit(1)


config_app = typer.Typer(name="config", help="API key ve konfigürasyon yönetimi komutları.")
app.add_typer(config_app)


@config_app.command("set")
def config_set(
    provider: str = typer.Option(
        ..., "--provider", "-p", help="LLM Sağlayıcı adı (openai, anthropic, gemini, groq, deepseek, ollama)"
    ),
    api_key: Optional[str] = typer.Option(None, "--api-key", "-k", help="Kaydedilecek API Key değeri"),
    base_url: Optional[str] = typer.Option(None, "--base-url", "-u", help="OpenAI formatında Base URL"),
    model: Optional[str] = typer.Option(None, "--model", "-m", help="Varsayılan model adı"),
    default: bool = typer.Option(False, "--default", "-d", help="Varsayılan sağlayıcı olarak ayarla"),
):
    """
    Belirtilen LLM sağlayıcısının API Key, Base URL ve Model değerlerini lokal hafızaya (~/.config/robo-market-agent/config.json) kaydeder.
    """
    config = _load_config()
    store = _get_credential_store()
    p_name = provider.lower().strip()
    if api_key is not None:
        store.set_secret(f"{p_name}_api_key", api_key)
        config.pop(f"{p_name}_api_key", None)
        if store.is_plaintext_fallback:
            console.print(
                "[yellow]Uyarı:[/yellow] OS credential store bulunamadı; anahtar 0600 izinli yerel dosyaya kaydedildi."
            )
    if base_url is not None:
        config[f"{p_name}_base_url"] = base_url
    if model is not None:
        config[f"{p_name}_model"] = model
    if default:
        config["default_provider"] = p_name

    if config:
        _save_config(config)
    console.print(
        f"[bold green]✓[/bold green] '{p_name}' için konfigürasyon kaydedildi! (Secret backend: {store.backend_name})"
    )


@config_app.command("show")
def config_show():
    """
    Hafızadaki kayıtlı API key'leri ve varsayılan konfigürasyonu gösterir.
    """
    config = _load_config()
    store = _get_credential_store()
    stored_keys = {
        f"{prov}_api_key": secret for prov in KNOWN_PROVIDERS if (secret := store.get_secret(f"{prov}_api_key")) is not None
    }
    combined = {**config, **stored_keys}
    if not combined:
        console.print("[yellow]Henüz hafızada kayıtlı bir konfigürasyon bulunmuyor.[/yellow]")
        console.print("[dim]Örnek kaydetme: robo-agent config set --provider deepseek --api-key SIZIN_KEYINIZ[/dim]")
        return

    table = Table(title=f"Kayıtlı Konfigürasyon ({CONFIG_FILE} · {store.backend_name})")
    table.add_column("Parametre", style="cyan")
    table.add_column("Değer", style="green")

    for k, v in combined.items():
        masked_v = v[:4] + "..." + v[-4:] if "api_key" in k and len(v) > 8 else ("****" if "api_key" in k else v)
        table.add_row(k, masked_v)

    console.print(table)


@config_app.command("clear")
def config_clear():
    """
    Hafızadaki tüm kayıtlı API key'leri siler.
    """
    store = _get_credential_store()
    cleared = False
    for prov in KNOWN_PROVIDERS:
        key_name = f"{prov}_api_key"
        if store.get_secret(key_name) is not None:
            store.delete_secret(key_name)
            cleared = True
    if CONFIG_FILE.exists():
        CONFIG_FILE.unlink()
        cleared = True
    if cleared:
        console.print("[bold green]✓[/bold green] Hafızadaki konfigürasyon ve kimlik bilgileri başarıyla temizlendi.")
    else:
        console.print("[yellow]Temizlenecek konfigürasyon bulunamadı.[/yellow]")


@app.command()
def run(
    prompt: str = typer.Argument(..., help="Yapmak istediğiniz donanım projesinin açıklaması"),
    provider: Optional[str] = typer.Option(
        None, "--provider", "-p", help="LLM Sağlayıcı: openai, anthropic, gemini, groq, deepseek, ollama, mock"
    ),
    api_key: str = typer.Option("", "--api-key", "-k", help="LLM API Anahtarı (Komut anında geçmek için)"),
    base_url: Optional[str] = typer.Option(
        None,
        "--base-url",
        "-u",
        help="OpenAI formatında Base URL (Örn: https://api.openai.com/v1, https://openrouter.ai/api/v1)",
    ),
    model: Optional[str] = typer.Option(
        None, "--model", "-m", help="Model adı (Örn: gpt-4o, deepseek-chat, llama-3.3-70b-versatile)"
    ),
    no_cache: bool = typer.Option(False, "--no-cache", help="Arama önbelleğini (cache) devre dışı bırakır"),
    checkpoint: Optional[Path] = typer.Option(None, "--checkpoint", help="Planlama adımlarını bu yerel dosyaya kaydet"),
    resume: bool = typer.Option(False, "--resume", help="--checkpoint dosyasındaki tamamlanmış planlamadan devam et"),
):
    """
    Donanım projenizi analiz eder, Malzeme Listesini (BOM) çıkartır, uyumluluğu denetler ve en ucuz sepet kombinasyonunu hesaplar.
    """
    if resume and checkpoint is None:
        raise typer.BadParameter("--resume için --checkpoint PATH gerekir")
    config = _load_config()
    default_prov = config.get("default_provider")
    if not provider:
        if default_prov:
            selected_provider = default_prov
        elif os.getenv("OPENAI_API_KEY") or _get_api_key("openai", ""):
            selected_provider = "openai"
        else:
            selected_provider = "mock"
    else:
        selected_provider = provider

    console.print(
        Panel(
            f"[bold cyan]Robo Market AI Agent[/bold cyan]\n[gray]Proje İstegi:[/gray] {prompt}\n[gray]Sağlayıcı:[/gray] [bold yellow]{selected_provider}[/bold yellow]",
            title="🤖 Donanım Asistanı",
        )
    )

    resolved_key = _get_api_key(selected_provider, api_key)
    active_secrets = [s for s in (api_key, resolved_key) if s]
    redactor = SecretRedactingFilter(active_secrets)
    root_logger = logging.getLogger()
    root_logger.addFilter(redactor)
    try:
        llm_provider = _get_provider(selected_provider, api_key, model, base_url)

        search_service = SearchService(use_cache=not no_cache)
        agent = RoboMarketAgent(llm_provider=llm_provider, search_service=search_service)

        with console.status("[bold green]Proje analiz ediliyor, BOM oluşturuluyor ve mağazalar taranıyor...[/bold green]"):
            try:
                report = agent.run(prompt, checkpoint_path=checkpoint, resume=resume)
            except CheckpointError as exc:
                console.print(f"[red]Checkpoint hatası:[/red] {redact_secrets(str(exc), active_secrets)}")
                raise typer.Exit(code=1) from exc
    finally:
        root_logger.removeFilter(redactor)

    # 1. Proje Gereksinimleri
    console.print("\n[bold yellow]📌 1. Proje Gereksinimleri[/bold yellow]")
    console.print(f" • [bold]Proje Tipi:[/bold] {report.project_requirements.project_type}")
    if report.project_requirements.power_source:
        console.print(f" • [bold]Güç Kaynağı:[/bold] {report.project_requirements.power_source}")
    if report.project_requirements.wireless_protocol:
        console.print(f" • [bold]Kablosuz Protokol:[/bold] {report.project_requirements.wireless_protocol}")

    # 2. Malzeme Listesi (BOM)
    console.print("\n[bold yellow]📦 2. Malzeme Listesi (BOM)[/bold yellow]")
    bom_table = Table(show_header=True, header_style="bold magenta")
    bom_table.add_column("Kategori")
    bom_table.add_column("Adet", justify="right")
    bom_table.add_column("Bileşen Adı")
    bom_table.add_column("Özellikler")

    for comp in report.bom.components:
        bom_table.add_row(comp.category, str(comp.quantity), comp.name, comp.specifications)
    console.print(bom_table)

    # 3. Uyumluluk Kontrolü
    console.print("\n[bold yellow]⚡ 3. Donanım Uyumluluk Raporu[/bold yellow]")
    if report.compatibility_report.is_compatible:
        console.print("[bold green]✓ Kritik donanım veya voltaj çakışması tespit edilmedi.[/bold green]")
    for issue in report.compatibility_report.issues:
        color = "red" if issue.severity.value == "error" else "yellow"
        console.print(f" [{color}][{issue.severity.value.upper()}][/{color}] {issue.description}")
        console.print(f"   └─ [bold green]Önerilen Çözüm:[/bold green] {issue.suggested_fix}")

    # 4. Alışveriş Sepeti Optimizasyonu
    console.print("\n[bold yellow]🛒 4. Optimize Alışveriş Sepeti Tavsiyesi[/bold yellow]")
    console.print(f" Strateji: [bold cyan]{report.optimization_result.strategy}[/bold cyan]")
    console.print(f" Genel Toplam (Kargo Dahil): [bold green]{report.optimization_result.grand_total:.2f} TL[/bold green]\n")

    for sg in report.optimization_result.store_groups:
        console.print(
            f" [bold underline]Mağaza: {sg.store}[/bold underline] (Ürün: {sg.subtotal:.2f} TL | Kargo: {sg.shipping_cost:.2f} TL | Mağaza Toplamı: {sg.total:.2f} TL)"
        )
        for item in sg.items:
            console.print(f"   * {item.quantity}x [bold]{item.product_name}[/bold] - {item.unit_price:.2f} TL -> {item.url}")

    console.print(Panel(report.summary_markdown, title="📝 Özet Rapor", expand=False))


def main():
    """
    CLI Entrypoint with smart subcommand auto-routing.
    Allows running `robo-agent "Project description"` directly without explicitly typing `run`.
    """
    if len(sys.argv) > 1:
        first_arg = sys.argv[1].lower()
        subcommands = {"run", "config", "--help", "-h", "--install-completion", "--show-completion"}
        if first_arg not in subcommands and not first_arg.startswith("-"):
            sys.argv.insert(1, "run")
    app()


if __name__ == "__main__":
    main()

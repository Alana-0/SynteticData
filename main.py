from __future__ import annotations

import argparse
from pathlib import Path

from sqlalchemy.exc import SQLAlchemyError

from src.config.settings import Settings
from backend.api.runner import run_api
from src.dashboards.analytics_exporter import export_analytics
from src.dashboards.frontend_runner import run_frontend
from src.database.connection import build_engine
from src.mining.patterns import mine_patterns
from src.parser.schema_reader import analyze_schema
from src.public_health.pipeline import (
    extract_public_health,
    load_public_health,
    transform_public_health,
)
from src.profiling.data_profiler import profile_data
from src.profiling.trainer import train_generator
from src.reports.final_report import generate_final_report
from src.synthetic.generator import generate_synthetic_data
from src.synthetic.loader import load_synthetic_data
from src.utils.doctor import run_doctor
from src.utils.logging import configure_logging, get_logger
from src.validation.statistical import validate_synthetic_data


LOGGER = get_logger(__name__)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Pipeline de dados sinteticos hospitalares para PostgreSQL."
    )

    def add_common_options(target: argparse.ArgumentParser, suppress_defaults: bool = False) -> None:
        default = argparse.SUPPRESS if suppress_defaults else None
        target.add_argument(
            "--env-file",
            default=argparse.SUPPRESS if suppress_defaults else ".env",
            help="Arquivo .env local.",
        )
        target.add_argument("--source-schema", default=default, help="Schema real de origem.")
        target.add_argument("--target-schema", default=default, help="Schema sintetico de destino.")
        target.add_argument("--rows", type=int, default=default, help="Registros por tabela sintetica.")
        target.add_argument(
            "--min-support",
            type=float,
            default=default,
            help="Suporte minimo para mineracao de padroes.",
        )
        target.add_argument(
            "--min-confidence",
            type=float,
            default=default,
            help="Confianca minima para regras de associacao.",
        )
        target.add_argument(
            "--max-mining-rows",
            type=int,
            default=default,
            help="Maximo de linhas por tabela na mineracao local.",
        )
        target.add_argument(
            "--dashboard-port",
            type=int,
            default=default,
            help="Porta local do frontend React.",
        )
        target.add_argument(
            "--api-port",
            type=int,
            default=default,
            help="Porta local da API analitica.",
        )
        target.add_argument("--seed", type=int, default=default, help="Seed aleatoria.")
        target.add_argument("--trained", action="store_true", default=argparse.SUPPRESS if suppress_defaults else False)
        target.add_argument("--max-profile-tables", type=int, default=default, help="Limite de tabelas no perfilamento.")
        target.add_argument("--include", nargs="*", default=default, help="Tabelas a incluir.")
        target.add_argument("--exclude", nargs="*", default=default, help="Tabelas a excluir.")
        target.add_argument(
            "--replace-synthetic",
            action="store_true",
            default=argparse.SUPPRESS if suppress_defaults else False,
            help="Remove e recria somente tabelas no schema sintetico de destino.",
        )

    add_common_options(parser)

    sub = parser.add_subparsers(dest="command", required=True)
    for command in (
        "analyze-schema",
        "extract-public-health",
        "transform-public-health",
        "load-public-health",
        "profile-data",
        "train-generator",
        "generate-synthetic",
        "load-postgres",
        "load-synthetic",
        "validate",
        "mine-patterns",
        "export-analytics",
        "start-api",
        "start-dashboard",
        "quickstart",
        "doctor",
        "report",
        "run-all",
    ):
        add_common_options(sub.add_parser(command), suppress_defaults=True)
    return parser


def apply_overrides(settings: Settings, args: argparse.Namespace) -> Settings:
    return settings.with_overrides(
        source_schema=args.source_schema,
        synthetic_schema=args.target_schema,
        default_rows_per_table=args.rows,
        random_seed=args.seed,
    )


def main() -> None:
    args = build_parser().parse_args()
    settings = apply_overrides(Settings.from_env_file(args.env_file), args)
    configure_logging(settings.log_level)
    engine = build_engine(settings)

    metadata_path = Path("docs/schema_analysis/schema_metadata.json")
    synthetic_dir = Path("output/synthetic")

    try:
        if args.command in {"analyze-schema", "run-all"}:
            analyze_schema(engine, settings, include=args.include, exclude=args.exclude)

        if args.command in {"extract-public-health", "run-all"}:
            extract_public_health()

        if args.command in {"transform-public-health", "run-all"}:
            transform_public_health()

        if args.command in {"load-public-health", "run-all"}:
            load_public_health(engine=engine, settings=settings)

        if args.command in {"profile-data", "run-all"}:
            profile_data(engine=engine, settings=settings, max_tables=getattr(args, "max_profile_tables", None))

        if args.command in {"train-generator", "run-all"}:
            train_generator()

        if args.command in {"generate-synthetic", "run-all"}:
            generate_synthetic_data(
                metadata_path=metadata_path,
                output_dir=synthetic_dir,
                settings=settings,
                include=args.include,
                exclude=args.exclude,
                model_path=Path("training/models/synthetic_model.json")
                if getattr(args, "trained", False) or args.command == "run-all"
                else None,
            )

        if args.command in {"load-postgres", "load-synthetic", "run-all"}:
            load_synthetic_data(
                engine=engine,
                metadata_path=metadata_path,
                synthetic_dir=synthetic_dir,
                settings=settings,
                replace=args.replace_synthetic or args.command == "run-all",
                include=args.include,
                exclude=args.exclude,
            )

        if args.command in {"validate", "run-all"}:
            validate_synthetic_data(
                engine=engine,
                metadata_path=metadata_path,
                synthetic_dir=synthetic_dir,
                settings=settings,
                include=args.include,
                exclude=args.exclude,
            )

        if args.command in {"mine-patterns", "run-all"}:
            mine_patterns(
                synthetic_dir=synthetic_dir,
                output_dir=Path("output/mining"),
                min_support=getattr(args, "min_support", None) or 0.05,
                min_confidence=getattr(args, "min_confidence", None) or 0.4,
                max_rows_per_table=getattr(args, "max_mining_rows", None) or 1000,
            )

        if args.command in {"export-analytics", "run-all"}:
            export_analytics()

        if args.command == "start-api":
            run_api(port=getattr(args, "api_port", None) or 8000)

        if args.command == "start-dashboard":
            run_frontend(
                port=getattr(args, "dashboard_port", None) or 5173,
                api_url=f"http://localhost:{getattr(args, 'api_port', None) or 8000}",
            )

        if args.command == "quickstart":
            LOGGER.info("Execucao rapida no Windows:")
            LOGGER.info("1) scripts\\setup.bat")
            LOGGER.info("2) Edite o arquivo .env e preencha POSTGRES_PASSWORD.")
            LOGGER.info("3) scripts\\run_all.bat")
            LOGGER.info("4) Em um terminal: scripts\\start_api.bat")
            LOGGER.info("5) Em outro terminal: scripts\\start_dashboard.bat")

        if args.command == "doctor":
            run_doctor(engine=engine, settings=settings)

        if args.command == "report":
            generate_final_report()
    except SQLAlchemyError as exc:
        LOGGER.error(
            "Falha ao acessar o PostgreSQL em %s:%s/%s. Verifique o .env e mantenha o banco esus.",
            settings.postgres_host,
            settings.postgres_port,
            settings.postgres_db,
        )
        raise SystemExit(str(exc).splitlines()[0]) from exc

    LOGGER.info("Comando finalizado: %s", args.command)


if __name__ == "__main__":
    main()

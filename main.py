from __future__ import annotations

import argparse


def parsear_argumentos() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Simulador estocástico de cruce semaforizado (NHPP + Monte Carlo + Webster)."
    )
    parser.add_argument("--todo", action="store_true", help="Ejecuta el estudio completo (N_rep=100).")
    parser.add_argument("--rapido", action="store_true", help="Ejecuta una corrida rápida (N_rep=20).")
    parser.add_argument("--replicas", type=int, default=None, help="Número personalizado de réplicas Monte Carlo.")
    parser.add_argument("--semilla", type=int, default=123456789, help="Semilla base del generador PCG64.")
    parser.add_argument("--salida", type=str, default="salidas", help="Directorio para CSV y gráficas.")
    parser.add_argument("--web", action="store_true", help="Inicia la interfaz web local.")
    parser.add_argument("--puerto", type=int, default=8000, help="Puerto local de la interfaz web.")
    return parser.parse_args()


def main() -> None:
    args = parsear_argumentos()
    if args.web:
        from view.web.server import iniciar_web

        iniciar_web(args.puerto, args.semilla, args.salida)
        return

    from controller.simulador_controller import SimuladorController

    controlador = SimuladorController(
        semilla_maestra=args.semilla,
        directorio_salidas=args.salida,
    )

    if args.replicas is not None:
        controlador.ejecutar_estudio_completo(n_replicas=args.replicas)
    elif args.todo:
        controlador.ejecutar_estudio_completo(n_replicas=100)
    elif args.rapido:
        controlador.ejecutar_estudio_completo(n_replicas=20)
    else:
        controlador.iniciar_interactivo()


if __name__ == "__main__":
    main()

# Optimización de un cruce semaforizado · versión web 1.0

Simulador estocástico de un cruce aislado con dos vías y un carril equivalente por acceso. El proyecto estudia cómo cambian las colas y la demora al modificar el ciclo y el reparto de verde. Usa llegadas Poisson con intensidad variable, simulación de eventos discretos y réplicas de Monte Carlo. La fórmula de Webster sirve como referencia analítica bajo demanda estacionaria subsaturada.

## Ejecutar en Linux

Abre una terminal en la carpeta del proyecto. Se requiere Python 3 y el módulo `venv` (en algunas distribuciones se instala por separado, por ejemplo con el paquete `python3-venv`). Crea un entorno virtual e instala las dependencias:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Inicia el servidor local:

```bash
python main.py --web
```

Abre [el simulador en el navegador](http://127.0.0.1:8000/) y deja la terminal abierta durante la demostración. La web funciona sin conexión una vez instaladas las dependencias. Usa `Ctrl+C` para detener el servidor. Si el puerto está ocupado, agrega `--puerto 8080` y abre la dirección que imprime la terminal.

Para volver a usar el proyecto en una terminal nueva, activa el entorno antes de ejecutar los comandos:

```bash
source .venv/bin/activate
```
### Demostración

1. La web arranca pausada a las **17:00**. Reproduce el plan A, pausa, avanza por evento o cambia la velocidad entre **0,5× y 20×**. Cambia al plan B para verlo a la misma hora.
2. Para probar otros valores, modifica el ciclo, el verde de la vía 1, el tiempo perdido, la semilla o las tasas de demanda. El verde de la vía 2 se actualiza al editar. Pulsa **Aplicar cambios** para generar las dos trazas.
3. En **Comparación y Webster**, la primera visita con el ejemplo calcula 100 réplicas por plan. Para otros parámetros elige el número de réplicas y pulsa **Calcular comparación**. Usa los gráficos para ver el efecto por vía y la calibración estacionaria para explicar Webster.

## Ejecutar la consola

```bash
python main.py
```

| Comando después de `main.py` | Qué ejecuta |
| --- | --- |
| Sin argumentos | Menú interactivo, incluida la prueba manual de una política |
| `--rapido` | Estudio con 20 réplicas por política |
| `--todo` | Estudio con 100 réplicas por política |
| `--replicas 5 --salida salidas_prueba` | Corrida breve que guarda sus archivos en otra carpeta |
| `--help` | Opciones disponibles, incluida la semilla |

## Escenarios y resultados

| Escenario | Uso |
| --- | --- |
| Demanda variable y descarga triangular | Comparar políticas durante un día con horas pico de 07:00 a 09:00 y de 17:00 a 19:00 |
| Demanda variable y descarga uniforme | Comparar la sensibilidad al cambiar la distribución de descarga con el mismo perfil de llegadas |
| Demanda estacionaria subsaturada | Contrastar la demora simulada con la referencia de Webster |

Los escenarios usan tasas sintéticas. El objetivo de la búsqueda en malla es minimizar la demora diaria esperada, en vehículo-minutos. El estudio también reporta espera media por vehículo, colas y vehículos atendidos. Los resultados se guardan por defecto en [`salidas/resultados/`](salidas/resultados/) y las figuras en [`salidas/graficas/`](salidas/graficas/).

## Código y pruebas

- [`model/`](model/) contiene escenarios, generador pseudoaleatorio y cálculos.
- [`controller/`](controller/) coordina los experimentos y exporta resultados.
- [`view/`](view/) contiene el menú de consola, las gráficas y la [interfaz web](view/web/).
- [`tests/`](tests/) contiene pruebas del modelo, la consola y una corrida completa de regresión.

```bash
python -m unittest discover -s tests -v
```


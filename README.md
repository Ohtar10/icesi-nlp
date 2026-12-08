# Universidad Icesi - Curso de Natural Language Processing (NLP)
Repositorio para material de apoyo al curso de NLP en Universidad Icesi, Cali, Colombia.


### Estructura del repositorio
```bash
├── environment.yaml
├── LICENSE
├── README.md
├── requirements.txt
├── Sesion1
│   ├── 1-fundamentos-nlp-con-spacy.ipynb
│   ├── 2-normalizacion-y-patrones.ipynb
│   ├── 3-embeddings-y-lstm-minimo.ipynb
│   ├── 4-lstm-avanzado-con-pytorch-lightning.ipynb
│   ├── moviereviews.tsv
│   ├── owlcreek.txt
│   ├── reaganomics.txt
│   └── tb_logs
├── Sesion2
│   └── 1-transformers-from-scratch.ipynb
├── Sesion3
│   └── 1-text-classification-with-hf.ipynb
├── Sesion4
│   └── 1-text-generation.ipynb
├── Sesion5
│   ├── 1-ollama-rag.ipynb
│   └── 2-ollama-langchain.ipynb
└── Sesion6
    ├── 1-herramientas-y-agentes-con-ollama.ipynb
    ├── 2-mcp-langchain-ollama.ipynb
    └── 3-chatbot-con-mcp-y-gradio.ipynb
```

Este repositorio esta diseñado para servir como referencia funcional de las lecciones del curso. Cada sesión del curso tiene su propio directorio con notebooks de Jupyter con el material técnico visto en las lecciones y de donde el estudiante se puede valer para hacer sus propios entregables.

Los notebooks pueden ser ejecutados en Google Colab de forma individual y auto-suficiente. Además, se ofrecen los respectivos environment.yaml y requirements.txt para crear en local via Anaconda o virtualenv un entorno de trabajo de python donde puedan ser ejecutados los ejercicios en forma local.

## Sesiones

### Sesión 1 - Fundamentos, normalización y secuencias
- [Fundamentos de NLP con spaCy](./Sesion1/1-fundamentos-nlp-con-spacy.ipynb)
- [Normalización, patrones y práctica guiada](./Sesion1/2-normalizacion-y-patrones.ipynb)
- [Embeddings y LSTM mínimo](./Sesion1/3-embeddings-y-lstm-minimo.ipynb)
- [LSTM avanzado con PyTorch Lightning y TensorBoard](./Sesion1/4-lstm-avanzado-con-pytorch-lightning.ipynb)

### Sesión 2 - Transformers
- [Transformers desde cero](./Sesion2/1-transformers-from-scratch.ipynb)

### Sesión 3 - BERT y Finetuning
- [Clasificación de texto con Hugging Face](./Sesion3/1-text-classification-with-hf.ipynb)

### Sesión 4 - Generación de texto
- [Generación de texto con modelos GPT](./Sesion4/1-text-generation.ipynb)

### Sesión 5 - Retrieval-Augmented Generation
- [Ollama RAG](./Sesion5/1-ollama-rag.ipynb)
- [RAG con Ollama y LangChain](./Sesion5/2-ollama-langchain.ipynb)

### Sesión 6 - Herramientas, agentes y MCP
- [Herramientas y agentes con Ollama](./Sesion6/1-herramientas-y-agentes-con-ollama.ipynb)
- [MCP con LangChain y Ollama](./Sesion6/2-mcp-langchain-ollama.ipynb)
- [Chatbot con MCP, Ollama y Gradio](./Sesion6/3-chatbot-con-mcp-y-gradio.ipynb) *(opcional avanzado)*

## Entregables y autograding (GitHub Actions)

Cada sesión tiene una tarea semanal que se entrega como un **Pull Request desde tu fork** de este repositorio. El PR **nunca se mergea**: su único propósito es disparar la validación y la pre-calificación automática de tu notebook.

### Cómo entregar (una sesión por PR)

1. Haz **fork** de este repositorio.
2. Crea una **rama nueva desde `main`** de tu fork (nunca desde la rama de una entrega anterior). Desde la web: *Branches → New branch → base: `main`*, nombre sugerido `entrega-sesionN`.
3. Sube tu notebook con *Add file → Upload files* a la ruta exacta:
   ```
   SesionN/entregas/<tu-usuario-de-github>.ipynb
   ```
4. Abre el PR contra este repositorio con un título que empiece con `[SesionN]`, p. ej. `[Sesion2] Clasificación de reseñas con BERT`.
5. **La primera vez** que abras un PR verás que los workflows piden aprobación: avísale al profesor para que haga clic en *Approve and run* una sola vez; de ahí en adelante todo corre automático.
6. Revisa el resultado en la pestaña **Checks** del PR (validación automática) y en los **comentarios** del PR (reporte con la rúbrica). Itera con nuevos commits al mismo PR.

### Reglas

- **Un PR = una sesión.** El PR solo puede contener tu archivo `SesionN/entregas/<tu-usuario>.ipynb`.
- No modifiques los notebooks de referencia (`SesionN/*.ipynb`), ni las carpetas `.github/` o `grading/`.
- Ejecuta todas las celdas antes de entregar (Kernel → Restart & Run All) para que el notebook tenga salidas de ejecución.
- El nombre del archivo debe ser exactamente tu usuario de GitHub.

### ¿Qué evalúa el autograding?

La rúbrica (en [`grading/rubric.md`](grading/rubric.md)) califica 4 dimensiones de 0 a 2 puntos cada una: notebook completo, reproducibilidad (por las salidas presentes), implementación sobre un dataset nuevo e innovación, más un score de contenido generado por IA que penaliza la nota. La calificación final la confirma el profesor.

## ⚙️ Requisitos e Instalação

### 1. Pré-requisitos

- Python 3.7 ou superior

### 2. Clonar ou copiar os ficheiros necessários

Certifica-te de que tens os seguintes ficheiros na mesma pasta:

- `analisador_cromatogramas.py` (script principal)
- `requirements.txt` (lista de dependências)

### 3. Instalação das dependências

Abre o terminal (ou Prompt de Comando no Windows), navega até à pasta do projeto e executa:

```bash
pip install -r requirements.txt
```

Este comando irá instalar automaticamente todas as bibliotecas necessárias, incluindo:

- `streamlit`
- `pandas`
- `numpy`
- `matplotlib`
- `yadg[ezchrom]` (para conversão de ficheiros `.dat`)
- `hplc` (para análise automática de picos)

> ⚠️ Nota: A aplicação funciona mesmo sem `yadg` ou `hplc`, mas com funcionalidades limitadas.

---

## 📄 Conteúdo do `requirements.txt`

Cria um ficheiro chamado `requirements.txt` com o seguinte conteúdo:

```txt
streamlit
pandas
numpy
matplotlib
yadg[ezchrom]
hplc
```

---

## 🚀 Como Executar a Aplicação

No terminal, corre o seguinte comando:

```bash
streamlit run analisador_cromatogramas.py
```

> Substitui `analisador_cromatogramas.py` pelo nome do teu ficheiro, se for diferente.

O Streamlit irá abrir automaticamente a aplicação no teu browser (geralmente em http://localhost:8501).

---

## 🧪 Funcionalidades da Aplicação

- **Conversão DAT → CSV**  
  Carrega ficheiros `.dat` provenientes do EZChrom e converte-os para `.csv` de forma simples.

- **Análise de Cromatogramas**  
  Carrega ficheiros `.csv`, visualiza os cromatogramas e aplica análise automática de picos (necessário `hplc`).

- **Interface Intuitiva**  
  A app está dividida por separadores, facilitando o uso e navegação.

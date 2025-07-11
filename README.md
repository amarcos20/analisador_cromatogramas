## ⚙️ Requisitos e Instalação

### 1. Pré-requisitos

- Python 3.7 ou superior

### 2. Clonar ou trasnferir os ficheiros necessários
Onde diz na visão inicial do github **CODE em **verde**** podemos transferir um zip com todos os ficheiros

Certificar de que tens os seguintes ficheiros na mesma pasta:

- `interface_polyfoxscreen.py` (script principal)
- `requirements.txt` (lista de dependências)

### 3. Instalação das dependências

No terminal (ou Prompt de Comando no Windows), navega até à pasta do projeto e executa:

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

> ⚠️ Nota: A aplicação não funciona mesmo sem `yadg` ou `hplc`.

---


## 🚀 Como Executar a Aplicação

No terminal, corre o seguinte comando:

```bash
streamlit run interface_polyfoxscreen.py
```

O Streamlit irá abrir automaticamente a aplicação no browser (geralmente em http://localhost:8501).

---

## 🧪 Funcionalidades da Aplicação

- **Conversão DAT → CSV**  
  Carrega ficheiros `.dat` provenientes do EZChrom e converte-os para `.csv` de forma simples.

- **Análise de Cromatogramas**  
  Carrega ficheiros `.csv`, visualiza os cromatogramas e retorna dados dos picos .

- **Interface *  
  A app está dividida por separadores, sendo o terceiro apenas informativo.

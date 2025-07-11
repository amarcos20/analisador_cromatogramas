"""
Analisador de Cromatogramas com Conversão DAT
===========================================

Uma aplicação Streamlit para análise de cromatogramas e conversão de ficheiros .dat.

Autor: [Seu Nome]
Data: 2025
Versão: 2.0

Dependências:
- streamlit
- pandas
- numpy
- matplotlib
- yadg[ezchrom] (opcional, para conversão .dat)
- hplc (opcional, para análise de picos)
"""

import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import io
import os
import tempfile
import zipfile
from pathlib import Path
from typing import Dict, Any, Optional, Tuple, List
import logging

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ============================================================================
# CONFIGURAÇÃO E VERIFICAÇÃO DE DEPENDÊNCIAS
# ============================================================================

class Dependencies:
    """Gerencia a verificação e estado das dependências opcionais."""

    def __init__(self):
        self.hplc_available = self._check_hplc()
        self.yadg_available = self._check_yadg()

    def _check_hplc(self) -> bool:
        """Verifica se a biblioteca HPLC está disponível."""
        try:
            from hplc.quant import Chromatogram
            from hplc.io import load_chromatogram
            return True
        except ImportError:
            logger.warning("Biblioteca HPLC não encontrada")
            return False

    def _check_yadg(self) -> bool:
        """Verifica se a biblioteca YADG está disponível."""
        try:
            from yadg.extractors.ezchrom.dat import extract_from_path
            return True
        except ImportError:
            logger.warning("Biblioteca YADG não encontrada")
            return False

# Instância global das dependências
deps = Dependencies()

# ============================================================================
# CLASSES DE CONFIGURAÇÃO
# ============================================================================

class AppConfig:
    """Configurações da aplicação."""

    PAGE_TITLE = "Analisador de Cromatogramas"
    PAGE_ICON = "📊"
    LAYOUT = "wide"

    # Configurações padrão para análise
    DEFAULT_TIMEZONE = "Europe/Lisbon"
    DEFAULT_ANALYSIS_PARAMS = {
        'correct_baseline': False,
        'approx_peak_width': 0.1,
        'buffer': 100,
        'prominence': 0.02
    }

    # Colunas padrão para dados convertidos
    TIME_COLUMN = 'time'
    SIGNAL_COLUMN = 'signal'

class TimeUnits:
    """Unidades de tempo suportadas."""

    SECONDS = "Segundos"
    MINUTES = "Minutos"
    MILLISECONDS = "Milisegundos"

    @classmethod
    def get_all(cls) -> List[str]:
        return [cls.SECONDS, cls.MINUTES, cls.MILLISECONDS]

# ============================================================================
# UTILITÁRIOS E FUNÇÕES DE APOIO
# ============================================================================

class FileUtils:
    """Utilitários para manipulação de ficheiros."""

    @staticmethod
    def create_temp_file(file_content: bytes, suffix: str = '.dat') -> str:
        """Cria um ficheiro temporário com o conteúdo fornecido."""
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp_file:
            tmp_file.write(file_content)
            return tmp_file.name

    @staticmethod
    def cleanup_temp_file(file_path: str) -> None:
        """Remove um ficheiro temporário."""
        try:
            os.unlink(file_path)
        except OSError as e:
            logger.warning(f"Erro ao remover ficheiro temporário {file_path}: {e}")

class DataProcessor:
    """Classe para processamento de dados de cromatografia."""

    @staticmethod
    def convert_time_to_minutes(data: pd.DataFrame, time_col: str, time_unit: str) -> pd.DataFrame:
        """
        Converte a coluna de tempo para minutos.

        Args:
            data: DataFrame com os dados
            time_col: Nome da coluna de tempo
            time_unit: Unidade de tempo original

        Returns:
            DataFrame com tempo convertido para minutos
        """
        data_copy = data.copy()

        if time_col not in data_copy.columns:
            st.error(f"Coluna de tempo '{time_col}' não encontrada")
            return data_copy

        conversion_factors = {
            TimeUnits.SECONDS: 60,
            TimeUnits.MILLISECONDS: 60000,
            TimeUnits.MINUTES: 1
        }

        factor = conversion_factors.get(time_unit, 1)
        if factor != 1:
            data_copy[time_col] = data_copy[time_col] / factor

        return data_copy

# ============================================================================
# CONVERSÃO DE FICHEIROS .DAT
# ============================================================================

class DatConverter:
    """Classe para conversão de ficheiros .dat para CSV."""

    @staticmethod
    @st.cache_data
    def convert_multiple_dat_files(uploaded_files, timezone: str = AppConfig.DEFAULT_TIMEZONE) -> Dict[str, pd.DataFrame]:
        """
        Converte múltiplos ficheiros .dat para DataFrames.

        Args:
            uploaded_files: Lista de ficheiros carregados
            timezone: Timezone para os cromatogramas

        Returns:
            Dicionário com nome do ficheiro como chave e DataFrame como valor
        """
        if not deps.yadg_available:
            st.error("❌ Biblioteca YADG não disponível para conversão de ficheiros .dat")
            return {}

        from yadg.extractors.ezchrom.dat import extract_from_path

        converted_files = {}
        total_files = len(uploaded_files)

        if total_files == 0:
            return converted_files

        progress_bar = st.progress(0, text="A iniciar conversão...")

        for i, uploaded_file in enumerate(uploaded_files):
            progress_text = f"A converter {uploaded_file.name} ({i+1}/{total_files})..."
            progress_bar.progress((i + 1) / total_files, text=progress_text)

            if not uploaded_file.name.endswith('.dat'):
                st.warning(f"Ficheiro {uploaded_file.name} não é um ficheiro .dat")
                continue

            try:
                # Criar ficheiro temporário
                tmp_file_path = FileUtils.create_temp_file(uploaded_file.getvalue())

                # Extrair dados usando YADG
                tree = extract_from_path(tmp_file_path, timezone=timezone)
                nodes = list(tree.values())

                if not nodes:
                    st.warning(f"⚠️ Nenhum nó encontrado no ficheiro {uploaded_file.name}")
                    continue

                # Processar primeiro nó
                node = nodes[0]
                time_data = node.coords["elution_time"].to_numpy()
                signal_data = node["signal"].values.squeeze()

                # Criar DataFrame
                df = pd.DataFrame({
                    AppConfig.TIME_COLUMN: time_data,
                    AppConfig.SIGNAL_COLUMN: signal_data
                })

                converted_files[uploaded_file.name] = df

            except Exception as e:
                st.error(f"❌ Erro ao converter {uploaded_file.name}: {str(e)}")
                logger.error(f"Erro na conversão de {uploaded_file.name}: {e}")

            finally:
                # Limpar ficheiro temporário
                FileUtils.cleanup_temp_file(tmp_file_path)

        progress_bar.empty()
        return converted_files

# ============================================================================
# ANÁLISE DE CROMATOGRAMAS
# ============================================================================

class ChromatogramAnalyzer:
    """Classe para análise de cromatogramas usando a biblioteca HPLC."""

    @staticmethod
    @st.cache_data
    def analyze_chromatogram(
        data_df: pd.DataFrame,
        time_col: str,
        signal_col: str,
        params: Dict[str, Any]
    ) -> Tuple[Optional[object], pd.DataFrame]:
        """
        Analisa um cromatograma e detecta picos.

        Args:
            data_df: DataFrame com os dados
            time_col: Nome da coluna de tempo
            signal_col: Nome da coluna de sinal
            params: Parâmetros de análise

        Returns:
            Tupla com objeto Chromatogram e DataFrame com dados dos picos
        """
        if not deps.hplc_available:
            st.error("❌ Biblioteca HPLC não disponível para análise de picos")
            return None, pd.DataFrame()

        from hplc.quant import Chromatogram

        try:
            # Verificar se as colunas existem
            if time_col not in data_df.columns or signal_col not in data_df.columns:
                st.error(f"Colunas '{time_col}' ou '{signal_col}' não encontradas")
                return None, pd.DataFrame()

            # Criar objeto Chromatogram
            chromatogram = Chromatogram(
                data_df,
                cols={AppConfig.TIME_COLUMN: time_col, AppConfig.SIGNAL_COLUMN: signal_col}
            )

            # Detectar picos
            peak_data = chromatogram.fit_peaks(
                correct_baseline=params.get('correct_baseline', False),
                approx_peak_width=params.get('approx_peak_width', 0.1),
                buffer=params.get('buffer', 100),
                prominence=params.get('prominence', 0.02)
            )

            return chromatogram, peak_data

        except Exception as e:
            st.error(f"❌ Erro na análise: {str(e)}")
            logger.error(f"Erro na análise de cromatograma: {e}")
            return None, pd.DataFrame()

# ============================================================================
# VISUALIZAÇÃO
# ============================================================================

class ChromatogramPlotter:
    """Classe para criação de gráficos de cromatogramas."""

    @staticmethod
    def plot_chromatogram(
        data_df: pd.DataFrame,
        peak_data: pd.DataFrame,
        filename: str = "Cromatograma"
    ) -> plt.Figure:
        """
        Cria um gráfico do cromatograma com picos detectados.

        Args:
            data_df: DataFrame com dados do cromatograma
            peak_data: DataFrame com dados dos picos
            filename: Nome do ficheiro para o título

        Returns:
            Figura matplotlib
        """
        fig, ax = plt.subplots(figsize=(12, 6))

        # Plotar cromatograma
        ax.plot(
            data_df[AppConfig.TIME_COLUMN],
            data_df[AppConfig.SIGNAL_COLUMN],
            'b-',
            linewidth=1,
            label='Cromatograma'
        )

        # Plotar picos se detectados
        if not peak_data.empty and 'rt' in peak_data.columns and 'height' in peak_data.columns:
            ax.plot(
                peak_data['rt'],
                peak_data['height'],
                'ro',
                markersize=6,
                label='Picos Detectados'
            )

            # Linhas verticais nos picos
            ax.vlines(
                peak_data['rt'],
                0,
                peak_data['height'],
                color='red',
                linestyle='--',
                alpha=0.7,
                linewidth=1
            )

            # Numerar picos
            for i, row in peak_data.iterrows():
                ax.annotate(
                    str(i + 1),
                    (row['rt'], row['height']),
                    xytext=(5, 5),
                    textcoords='offset points',
                    fontsize=9,
                    ha='left',
                    va='bottom',
                    bbox=dict(boxstyle='round,pad=0.3', facecolor='white', alpha=0.8)
                )

        # Configurar gráfico
        ax.set_xlabel('Tempo de Retenção (min)')
        ax.set_ylabel('Sinal')
        ax.set_title(f'Cromatograma - {filename}')
        ax.grid(True, alpha=0.3)
        ax.legend()

        plt.tight_layout()
        return fig

# ============================================================================
# INTERFACE PRINCIPAL
# ============================================================================

class StreamlitApp:
    """Classe principal da aplicação Streamlit."""

    def __init__(self):
        self.setup_page()
        self.setup_session_state()

    def setup_page(self):
        """Configura a página do Streamlit."""
        st.set_page_config(
            page_title=AppConfig.PAGE_TITLE,
            page_icon=AppConfig.PAGE_ICON,
            layout=AppConfig.LAYOUT
        )

    def setup_session_state(self):
        """Inicializa o estado da sessão."""
        if 'analysis_params' not in st.session_state:
            st.session_state['analysis_params'] = AppConfig.DEFAULT_ANALYSIS_PARAMS.copy()

        if 'converted_files' not in st.session_state:
            st.session_state['converted_files'] = {}

    def show_header(self):
        """Mostra o cabeçalho da aplicação."""
        st.title(f"{AppConfig.PAGE_ICON} {AppConfig.PAGE_TITLE}")
        st.markdown("---")

        # Mostrar status das dependências
        col1, col2 = st.columns(2)
        with col1:
            if deps.hplc_available:
                st.success("✅ Biblioteca HPLC disponível")
            else:
                st.error("❌ Biblioteca HPLC não encontrada")
                st.info("Instale com: `pip install hplc`")

        with col2:
            if deps.yadg_available:
                st.success("✅ Biblioteca YADG disponível")
            else:
                st.error("❌ Biblioteca YADG não encontrada")
                st.info("Instale com: `pip install 'yadg[ezchrom]'`")

    def show_conversion_tab(self):
        """Mostra o separador de conversão de ficheiros .dat."""
        st.header("🔄 Conversão de Ficheiros .DAT para CSV")

        if not deps.yadg_available:
            st.warning("⚠️ Conversão de ficheiros .dat não disponível")
            return

        st.info("💡 Carregue ficheiros .dat para converter para formato CSV")

        # Configurações
        timezone = st.selectbox(
            "Timezone",
            ["Europe/Lisbon", "UTC", "Europe/London", "America/New_York", "Asia/Tokyo"],
            index=0,
            help="Selecione o timezone para os cromatogramas"
        )

        # Upload de ficheiros
        dat_files = st.file_uploader(
            "Carregar ficheiros .DAT",
            type=['dat'],
            accept_multiple_files=True,
            help="Selecione ficheiros .dat para conversão"
        )

        if dat_files:
            st.info(f"📁 {len(dat_files)} ficheiro(s) carregado(s)")

            if st.button("🚀 Converter Ficheiros", type="primary"):
                converted_files = DatConverter.convert_multiple_dat_files(dat_files, timezone)

                if converted_files:
                    st.success(f"✅ {len(converted_files)} ficheiro(s) convertido(s)")

                    # Mostrar preview
                    st.subheader("📋 Pré-visualização dos Dados")
                    for filename, df in converted_files.items():
                        with st.expander(f"📄 {filename.replace('.dat', '.csv')}"):
                            col1, col2 = st.columns(2)
                            with col1:
                                st.write(f"**Linhas:** {len(df)}")
                                st.write(f"**Colunas:** {list(df.columns)}")
                            with col2:
                                st.write("**Primeiras 5 linhas:**")
                                st.dataframe(df.head())

                    # Download ZIP
                    zip_data = self.create_download_zip(converted_files)
                    st.download_button(
                        label="💾 Descarregar Todos os CSV (ZIP)",
                        data=zip_data,
                        file_name="cromatogramas_convertidos.zip",
                        mime="application/zip"
                    )

                    # Guardar na sessão
                    st.session_state['converted_files'] = converted_files
                    st.info("💡 Ficheiros disponíveis para análise no separador 'Análise'")
                else:
                    st.error("❌ Nenhum ficheiro foi convertido")

    def show_analysis_tab(self):
        """Mostra o separador de análise de cromatogramas."""
        st.header("📈 Análise de Cromatogramas")

        # Sidebar com parâmetros
        self.show_analysis_sidebar()

        # Seleção de fonte de dados
        st.subheader("📁 Fonte de Dados")
        data_source = st.radio(
            "Escolha a fonte dos dados:",
            ["Ficheiros convertidos (.dat → csv)", "Carregar novos ficheiros"],
            index=0 if st.session_state['converted_files'] else 1
        )

        data_df, filename = self.get_data_source(data_source)

        if data_df is not None and filename:
            self.perform_analysis(data_df, filename)
        else:
            st.info("👆 Selecione uma fonte de dados para começar a análise")

    def show_analysis_sidebar(self):
        """Mostra a barra lateral com parâmetros de análise."""
        st.sidebar.header("⚙️ Parâmetros de Análise")

        if deps.hplc_available:
            st.session_state['analysis_params']['correct_baseline'] = st.sidebar.checkbox(
                "Correção de Baseline",
                value=st.session_state['analysis_params']['correct_baseline'],
                help="Ativa a correção da linha de base"
            )

            st.session_state['analysis_params']['approx_peak_width'] = st.sidebar.slider(
                "Largura dos Picos",
                0.01, 5.0,
                value=st.session_state['analysis_params']['approx_peak_width'],
                step=0.01,
                help="Largura aproximada dos picos (minutos)"
            )

            st.session_state['analysis_params']['buffer'] = st.sidebar.slider(
                "Buffer",
                10, 500,
                value=st.session_state['analysis_params']['buffer'],
                step=10,
                help="Tamanho da janela para cálculos"
            )

            st.session_state['analysis_params']['prominence'] = st.sidebar.slider(
                "Proeminência",
                0.001, 1.0,
                value=st.session_state['analysis_params']['prominence'],
                step=0.001,
                help="Limiar de proeminência para detecção de picos"
            )
        else:
            st.sidebar.warning("Parâmetros não disponíveis (biblioteca HPLC não encontrada)")

    def get_data_source(self, data_source: str) -> Tuple[Optional[pd.DataFrame], Optional[str]]:
        """Obtém os dados conforme a fonte selecionada."""
        if data_source == "Ficheiros convertidos (.dat → csv)":
            return self.get_converted_files_data()
        else:
            return self.get_uploaded_file_data()

    def get_converted_files_data(self) -> Tuple[Optional[pd.DataFrame], Optional[str]]:
        """Obtém dados dos ficheiros convertidos."""
        if not st.session_state['converted_files']:
            st.warning("⚠️ Nenhum ficheiro convertido disponível")
            return None, None

        file_options = list(st.session_state['converted_files'].keys())
        selected_file = st.selectbox(
            "Selecione o ficheiro:",
            file_options,
            format_func=lambda x: x.replace('.dat', '.csv')
        )

        if selected_file:
            data_df = st.session_state['converted_files'][selected_file]
            st.success(f"✅ Ficheiro {selected_file} carregado")
            return data_df, selected_file

        return None, None

    def get_uploaded_file_data(self) -> Tuple[Optional[pd.DataFrame], Optional[str]]:
        """Obtém dados de ficheiros carregados."""
        uploaded_file = st.file_uploader(
            "Carregar ficheiro CSV ou DAT",
            type=['csv', 'dat'],
            help="Carregue um ficheiro para análise"
        )

        if uploaded_file is None:
            return None, None

        if uploaded_file.name.endswith('.dat'):
            return self.process_dat_file(uploaded_file)
        else:
            return self.process_csv_file(uploaded_file)

    def process_dat_file(self, uploaded_file) -> Tuple[Optional[pd.DataFrame], Optional[str]]:
        """Processa um ficheiro .dat individual."""
        if not deps.yadg_available:
            st.error("❌ Conversão de .dat não disponível")
            return None, None

        converted_files = DatConverter.convert_multiple_dat_files([uploaded_file])

        if uploaded_file.name in converted_files:
            st.success("✅ Ficheiro .dat convertido")
            return converted_files[uploaded_file.name], uploaded_file.name
        else:
            st.error("❌ Falha na conversão")
            return None, None

    def process_csv_file(self, uploaded_file) -> Tuple[Optional[pd.DataFrame], Optional[str]]:
        """Processa um ficheiro CSV."""
        try:
            # Configurações CSV
            delimiter = st.selectbox(
                "Delimitador",
                [',', ';', '\t', ' '],
                index=0
            )

            # Tentar carregar o ficheiro
            try:
                data_df = pd.read_csv(uploaded_file, delimiter=delimiter, encoding='utf-8')
            except UnicodeDecodeError:
                data_df = pd.read_csv(uploaded_file, delimiter=delimiter, encoding='latin1')

            st.success("✅ Ficheiro CSV carregado")

            # Seleção de colunas
            columns = data_df.columns.tolist()
            col1, col2, col3 = st.columns(3)

            with col1:
                time_col = st.selectbox("Coluna de Tempo", columns, index=0)
            with col2:
                signal_col = st.selectbox("Coluna de Sinal", columns, index=1 if len(columns) > 1 else 0)
            with col3:
                time_unit = st.selectbox("Unidade de Tempo", TimeUnits.get_all(), index=0)

            # Converter tempo e padronizar colunas
            processed_df = DataProcessor.convert_time_to_minutes(data_df, time_col, time_unit)
            processed_df = processed_df.rename(columns={
                time_col: AppConfig.TIME_COLUMN,
                signal_col: AppConfig.SIGNAL_COLUMN
            })

            return processed_df, uploaded_file.name

        except Exception as e:
            st.error(f"❌ Erro ao processar CSV: {str(e)}")
            return None, None

    def perform_analysis(self, data_df: pd.DataFrame, filename: str):
        """Realiza a análise do cromatograma."""
        if st.button("🚀 Analisar Cromatograma", type="primary"):
            with st.spinner("A analisar..."):
                # Converter tempo para minutos se necessário
                if AppConfig.TIME_COLUMN not in data_df.columns:
                    st.error("Dados não estão no formato esperado")
                    return

                # Análise
                chromatogram, peak_data = ChromatogramAnalyzer.analyze_chromatogram(
                    data_df,
                    AppConfig.TIME_COLUMN,
                    AppConfig.SIGNAL_COLUMN,
                    st.session_state['analysis_params']
                )

                # Resultados
                st.header("📈 Resultados da Análise")

                # Gráfico
                st.subheader("Cromatograma")
                fig = ChromatogramPlotter.plot_chromatogram(data_df, peak_data, filename)
                st.pyplot(fig)
                plt.close(fig)

                # Informações dos picos
                self.show_peak_information(peak_data)

    def show_peak_information(self, peak_data: pd.DataFrame):
        """Mostra informações sobre os picos detectados."""
        st.subheader("Informações dos Picos")

        if deps.hplc_available and not peak_data.empty:
            st.metric("Picos Detectados", len(peak_data))
            st.dataframe(peak_data)

            # Download
            csv_data = peak_data.to_csv(index=False).encode('utf-8')
            st.download_button(
                label="💾 Descarregar Dados dos Picos",
                data=csv_data,
                file_name="picos_detectados.csv",
                mime="text/csv"
            )

            # Estatísticas
            if 'height' in peak_data.columns and 'area' in peak_data.columns:
                st.subheader("📊 Estatísticas")
                col1, col2 = st.columns(2)

                with col1:
                    st.metric("Altura Média", f"{peak_data['height'].mean():.3f}")
                    st.metric("Altura Máxima", f"{peak_data['height'].max():.3f}")

                with col2:
                    st.metric("Área Total", f"{peak_data['area'].sum():.3f}")
                    st.metric("Área Média", f"{peak_data['area'].mean():.3f}")
        else:
            if deps.hplc_available:
                st.warning("Nenhum pico detectado. Ajuste os parâmetros na barra lateral.")
            else:
                st.info("Análise de picos requer a biblioteca HPLC.")

    def show_info_tab(self):
        """Mostra o separador de informações."""
        st.header("📝 Informações")

        st.markdown("""
        ### 🔧 Dependências

        **Obrigatórias:**
        - `streamlit` - Interface web
        - `pandas` - Manipulação de dados
        - `matplotlib` - Gráficos
        - `numpy` - Cálculos numéricos
        - `yadg[ezchrom]` - Conversão de ficheiros .dat
        - `hplc` - Análise de picos

        ### 📊 Funcionalidades

        1. **Conversão DAT para CSV**
           - Suporte a múltiplos ficheiros
           - Configuração de timezone
           - Download em lote (ZIP)

        2. **Análise de Cromatogramas**
           - Detecção automática de picos
           - Parâmetros ajustáveis
           - Visualização interativa
           - Exportação de resultados

        3. **Formatos Suportados**
           - Ficheiros .dat (EZChrom)
           - Ficheiros .csv
           - Conversão automática de unidades de tempo

        ### 📈 Utilização

        1. **Para ficheiros .dat:** Carreguar diretamente no separador "Análise"
        2. **Para ficheiros .csv:** Carreguar diretamente no separador "Análise"
        3. **Ajuste os parâmetros** na barra lateral conforme necessário( os atuais )
        4. **Descarregue os resultados** nos formatos disponíveis
        """)

    def create_download_zip(self, converted_files: Dict[str, pd.DataFrame]) -> bytes:
        """Cria um arquivo ZIP com os ficheiros convertidos."""
        zip_buffer = io.BytesIO()

        with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
            for filename, df in converted_files.items():
                csv_filename = filename.replace('.dat', '.csv')
                csv_data = df.to_csv(index=False).encode('utf-8')
                zip_file.writestr(csv_filename, csv_data)

        zip_buffer.seek(0)
        return zip_buffer.getvalue()

    def run(self):
        """Executa a aplicação."""
        self.show_header()

        # Separadores
        tab1, tab2, tab3 = st.tabs([
            "🔄 Conversão DAT",
            "📈 Análise",
            "📝 Informações"
        ])

        with tab1:
            self.show_conversion_tab()

        with tab2:
            self.show_analysis_tab()

        with tab3:
            self.show_info_tab()

# ============================================================================
# PONTO DE ENTRADA
# ============================================================================

def main():
    """Função principal da aplicação."""
    app = StreamlitApp()
    app.run()

if __name__ == "__main__":
    main()
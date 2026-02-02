🏙️ BH Rising Analytics
Sistema de Inteligência Geoespacial para identificação de oportunidades de investimento urbano em Belo Horizonte. O projeto utiliza um pipeline ETL modular para transformar dados brutos em indicadores estratégicos de densidade e oportunidade.

📋 Arquitetura de Dados
O projeto segue a arquitetura Medallion para garantir a integridade dos dados:

Bronze: Dados brutos provenientes da PBH (CSV/Excel).

Silver: Dados limpos, tipados e enriquecidos com cálculos de geolocalização.

Gold: Tabelas analíticas finais e visualizações estratégicas (Mapas de Calor).

🛠️ Estrutura do Software
A lógica está encapsulada em módulos independentes no diretório src/:

extract.py: Ingestão de dados via Pandas.

transform.py: Lógica de negócio e cálculo dos scores de densidade/oportunidade.

analytics.py: Geração de insights e visualizações avançadas (Camada Gold).

quality.py: Validação de esquemas e integridade referencial.

main.py: Orquestrador central do fluxo ETL.

🚀 Como Executar
1. Preparação do Ambiente
PowerShell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
2. Processamento
Certifique-se de que os arquivos atividade_economica.csv e ponto_onibus.csv estejam em data/bronze/. Em seguida, execute:

PowerShell
python main.py
📊 Entregas (Outputs)
Os resultados são exportados para data/gold/, incluindo:

Tabelas: Top 25 bairros por oportunidade e densidade.

Visualizações: Mapas de calor em .png com rankings de visualização rápida.
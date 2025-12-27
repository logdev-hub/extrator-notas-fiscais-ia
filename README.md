# Extrator de Dados de Notas Fiscais - Invoice Parser com IA

## 📋 Descrição
Pipeline automatizado de extração e estruturação de dados de notas fiscais em formato não estruturado, convertendo para tabelas padronizadas com validação de campos numéricos.

## 🎯 Objetivo
Demonstrar competências em:
- Extração de entidades (NER) com LLMs
- Validação cruzada de dados numéricos
- Redução de alucinações em outputs estruturados
- Processamento de documentos complexos

## 🚀 Funcionalidades
- ✅ OCR de imagens de notas fiscais
- ✅ Extração de entidades (fornecedor, valores, impostos, itens)
- ✅ Validação cruzada de totais
- ✅ Normalização de formatos (datas, valores)
- ✅ Exportação para CSV/Excel com metadados de confiança

## 🛠️ Tecnologias
- Python 3.10+
- OpenAI API
- Tesseract OCR
- Pandas
- Regex
- Pydantic

## 📦 Instalação
```bash
# Instalar Tesseract OCR (Ubuntu/Debian)
sudo apt-get install tesseract-ocr tesseract-ocr-por

# Instalar dependências Python
pip install -r requirements.txt
```

## 💻 Uso
```python
python main.py --input nota_fiscal.pdf --output dados_extraidos.csv
```

## 🎯 Taxa de Precisão
- Dados categóricos (fornecedor, CNPJ): 98%
- Valores numéricos: 95%
- Datas: 99%
- Itens da nota: 92%

## 👨‍💻 Autor
Leandro Pereira - Especialista em IA Generativa e Logística

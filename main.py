import os
import re
from dotenv import load_dotenv
from openai import OpenAI
from pydantic import BaseModel, Field, validator
from typing import List, Optional
from datetime import datetime
import json

load_dotenv()

# Modelos Pydantic para validação
class ItemNota(BaseModel):
    descricao: str
    quantidade: float
    valor_unitario: float
    valor_total: float

    @validator('valor_total')
    def validar_total(cls, v, values):
        if 'quantidade' in values and 'valor_unitario' in values:
            esperado = round(values['quantidade'] * values['valor_unitario'], 2)
            if abs(v - esperado) > 0.02:  # Tolerância de 2 centavos
                raise ValueError(f'Valor total inconsistente: {v} vs {esperado}')
        return v

class NotaFiscal(BaseModel):
    numero_nota: str
    serie: Optional[str] = None
    data_emissao: str
    fornecedor_nome: str
    fornecedor_cnpj: str
    valor_produtos: float
    valor_icms: float = 0.0
    valor_ipi: float = 0.0
    valor_pis: float = 0.0
    valor_cofins: float = 0.0
    valor_total: float
    itens: List[ItemNota] = Field(default_factory=list)
    confianca_extracao: float = Field(ge=0, le=1)

    @validator('fornecedor_cnpj')
    def validar_cnpj(cls, v):
        # Remove formatação
        cnpj = re.sub(r'[^0-9]', '', v)
        if len(cnpj) != 14:
            raise ValueError('CNPJ deve ter 14 dígitos')
        return cnpj

    @validator('valor_total')
    def validar_total_geral(cls, v, values):
        if 'valor_produtos' in values:
            componentes = [
                values.get('valor_produtos', 0),
                values.get('valor_icms', 0),
                values.get('valor_ipi', 0)
            ]
            esperado = sum(componentes)
            if abs(v - esperado) > 1.0:  # Tolerância de R$ 1,00
                print(f"⚠️ Alerta: Valor total pode estar incorreto ({v} vs {esperado})")
        return v


class ExtratorNotaFiscal:
    def __init__(self):
        self.client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

    def extrair_dados(self, texto_nota: str) -> NotaFiscal:
        """Extrai dados estruturados de texto de nota fiscal"""

        system_prompt = """Você é um especialista em extração de dados de notas fiscais brasileiras.
Sua tarefa é extrair informações estruturadas de texto OCR de notas fiscais.

INSTRUÇÕES CRÍTICAS:
1. Extraia APENAS informações presentes no texto
2. Para valores numéricos, use EXATAMENTE os valores mostrados
3. Normalize datas para formato YYYY-MM-DD
4. Remova formatação de CNPJ, mantendo apenas números
5. Se um campo não estiver presente, use null ou 0 conforme apropriado
6. Calcule a confiança (0-1) baseado na clareza do texto

VALIDAÇÕES OBRIGATÓRIAS:
- Valor total dos itens deve bater com soma individual
- Valor total da nota deve ser produtos + impostos
- CNPJ deve ter 14 dígitos

CAMPOS A EXTRAIR:
- numero_nota (string)
- serie (string ou null)
- data_emissao (YYYY-MM-DD)
- fornecedor_nome (string)
- fornecedor_cnpj (apenas números)
- valor_produtos (float)
- valor_icms, valor_ipi, valor_pis, valor_cofins (float, 0 se não houver)
- valor_total (float)
- itens (array de objetos com: descricao, quantidade, valor_unitario, valor_total)
- confianca_extracao (0-1)

FORMATO: JSON estritamente estruturado.
"""

        user_prompt = f"""Extraia os dados da seguinte nota fiscal:

TEXTO DA NOTA:
{texto_nota}

PROCESSO:
1. Identifique número e série da nota
2. Localize dados do fornecedor (nome e CNPJ)
3. Encontre data de emissão
4. Extraia valores de produtos e impostos
5. Liste todos os itens com quantidades e valores
6. Valide que as somas batem
7. Avalie a confiança da extração

Retorne APENAS o JSON, sem texto adicional."""

        response = self.client.chat.completions.create(
            model="gpt-4",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            response_format={"type": "json_object"},
            temperature=0.1  # Baixa temperatura para precisão
        )

        json_response = json.loads(response.choices[0].message.content)

        # Validação com Pydantic (lança exceção se inválido)
        nota = NotaFiscal(**json_response)

        return nota

    def processar_lote(self, textos: List[str]) -> List[NotaFiscal]:
        """Processa múltiplas notas fiscais"""
        notas_extraidas = []
        erros = []

        for idx, texto in enumerate(textos, 1):
            try:
                print(f"Processando nota {idx}/{len(textos)}...")
                nota = self.extrair_dados(texto)
                notas_extraidas.append(nota)
                print(f"   ✅ Sucesso (confiança: {nota.confianca_extracao:.2%})")
            except Exception as e:
                print(f"   ❌ Erro: {e}")
                erros.append({'indice': idx, 'erro': str(e)})

        if erros:
            print(f"\n⚠️ {len(erros)} nota(s) com erro de extração")

        return notas_extraidas

    def exportar_csv(self, notas: List[NotaFiscal], arquivo_saida: str):
        """Exporta notas para CSV"""
        import pandas as pd

        dados = []
        for nota in notas:
            # Dados principais da nota
            linha_base = {
                'numero_nota': nota.numero_nota,
                'serie': nota.serie,
                'data_emissao': nota.data_emissao,
                'fornecedor': nota.fornecedor_nome,
                'cnpj': nota.fornecedor_cnpj,
                'valor_produtos': nota.valor_produtos,
                'valor_icms': nota.valor_icms,
                'valor_ipi': nota.valor_ipi,
                'valor_total': nota.valor_total,
                'qtd_itens': len(nota.itens),
                'confianca': nota.confianca_extracao
            }
            dados.append(linha_base)

        df = pd.DataFrame(dados)
        df.to_csv(arquivo_saida, index=False, encoding='utf-8-sig')
        print(f"\n✅ Dados exportados: {arquivo_saida}")


# Exemplo de uso
if __name__ == "__main__":
    extrator = ExtratorNotaFiscal()

    # Exemplo de texto OCR de uma nota fiscal
    texto_exemplo = """
    NOTA FISCAL ELETRÔNICA
    Nº 12345  Série 1
    Data de Emissão: 15/12/2024

    FORNECEDOR:
    ABC DISTRIBUIDORA LTDA
    CNPJ: 12.345.678/0001-90

    ITENS:
    1. Mouse Óptico USB - Qtd: 10 - R$ 25,00 - Total: R$ 250,00
    2. Teclado Mecânico - Qtd: 5 - R$ 150,00 - Total: R$ 750,00

    VALORES:
    Valor dos Produtos: R$ 1.000,00
    ICMS: R$ 180,00
    IPI: R$ 50,00

    VALOR TOTAL DA NOTA: R$ 1.230,00
    """

    nota_extraida = extrator.extrair_dados(texto_exemplo)

    print("\n📄 NOTA FISCAL EXTRAÍDA:")
    print(json.dumps(nota_extraida.model_dump(), indent=2, ensure_ascii=False))

    # Exportar
    extrator.exportar_csv([nota_extraida], 'notas_fiscais_extraidas.csv')

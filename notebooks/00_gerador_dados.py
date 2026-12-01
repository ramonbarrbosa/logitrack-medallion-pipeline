
# Geração base de uma fintech com dados fictícios.

import csv
import json
import os
import random
from datetime import datetime, timedelta

# Configuração inicial para reprodutibilidade
random.seed(42)

# Defina o diretório de saída (Ajuste se for rodar no Databricks Volumes/DBFS)
OUTPUT_DIR = "/Workspace/Users/ramonl.barbosa@hotmail.com/logitrack-medallion-pipeline/data/raw"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ---------------------------------------------------------
# 1. GERANDO TABELA DE ROTAS E CUSTOS (rotas_custos.csv)
# ---------------------------------------------------------
rotas_base = [
    ("R01", "São Paulo - SP", "Rio de Janeiro - RJ", 435, 1150.00, "TransSudeste"),
    ("R02", "São Paulo - SP", "Belo Horizonte - MG", 586, 1480.00, "TransSudeste"),
    ("R03", "São Paulo - SP", "Curitiba - PR", 408, 1050.00, "SulExpress"),
    ("R04", "Curitiba - PR", "Porto Alegre - RS", 711, 1890.00, "SulExpress"),
    ("R05", "Campinas - SP", "Ribeirão Preto - SP", 233, 620.00, "RápidoPaulista"),
    ("R06", "Rio de Janeiro - RJ", "Vitória - ES", 521, 1390.00, "LitoralLog"),
    ("R07", "Belo Horizonte - MG", "Uberlândia - MG", 543, 1420.00, "TransSudeste"),
    ("R08", "Joinville - SC", "Florianópolis - SC", 180, 490.00, "SulExpress"),
    ("R09", "São Paulo - SP", "Porto Alegre - RS", 1120, 2950.00, "VelozCargas"), # Rota crítica escondida
    ("R10", "Campinas - SP", "Curitiba - PR", 480, 1250.00, "VelozCargas"),       # Rota crítica escondida
]

# Injetando sujeiras propositais na tabela de rotas
rotas_sujas = []
for r in rotas_base:
    id_rota, origem, destino, dist, custo, transp = r
    # Variações de escrita e espaços extras
    if id_rota == "R01":
        origem = "  sao paulo - sp "
    elif id_rota == "R03":
        destino = "CURITIBA-PR"
    elif id_rota == "R06":
        transp = "litorallog "
    rotas_sujas.append([id_rota, origem, destino, dist, custo, transp])

# Adicionando uma linha duplicada com leve diferença
rotas_sujas.append(["R04", "Curitiba - PR", "Porto Alegre - RS", 711, 1890.00, "SulExpress"])

with open(f"{OUTPUT_DIR}/rotas_custos.csv", mode="w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f, delimiter=";")
    writer.writerow(["id_rota", "cidade_origem", "cidade_destino", "distancia_km", "custo_operacional_estimado", "transportadora"])
    writer.writerows(rotas_sujas)

print("Arquivo rotas_custos.csv gerado com sucesso!")

# ---------------------------------------------------------
# 2. GERANDO PEDIDOS DE FRETE (pedidos_frete.csv)
# ---------------------------------------------------------
NUM_PEDIDOS = 15000
clientes = [f"CLI_{str(i).zfill(3)}" for i in range(1, 51)]
tipos_carga = ["Eletrônicos", "Alimentos Secos", "Autopeças", "Têxtil", "Cosméticos"]
data_inicio_base = datetime(2026, 8, 1)

pedidos = []
ocorrencias = []

for i in range(1, NUM_PEDIDOS + 1):
    id_pedido = f"PED_{str(i).zfill(6)}"
    rota = random.choice(rotas_base)
    id_rota, _, _, dist, custo_base, transp = rota
    id_cliente = random.choice(clientes)
    carga = random.choice(tipos_carga)
    
    # Peso entre 50kg e 2500kg
    peso_kg = round(random.uniform(50.0, 2500.0), 2)
    
    # Valor cobrado pelo frete (normalmente custo_base * margem de 1.25 a 1.60)
    valor_frete = round(custo_base * random.uniform(1.25, 1.65) + (peso_kg * 0.15), 2)
    
    # Datas
    dias_offset = random.randint(0, 89)
    dt_coleta = data_inicio_base + timedelta(days=dias_offset)
    sla_dias = max(1, int(dist / 350) + 1)
    dt_prevista = dt_coleta + timedelta(days=sla_dias)
    
    # Lógica de negócio escondida (O "culpado" pelos atrasos e prejuízos):
    # A transportadora 'VelozCargas' nas rotas R09 e R10 está atrasando muito e cobrando frete subprecificado
    if transp == "VelozCargas":
        atraso = random.choices([0, 1, 3, 5, 7], weights=[0.2, 0.15, 0.3, 0.25, 0.1])[0]
        # Simulando precificação errada no sistema (frete menor que o custo)
        if random.random() < 0.65:
            valor_frete = round(custo_base * random.uniform(0.75, 0.95), 2)
    else:
        atraso = random.choices([-1, 0, 1, 2], weights=[0.2, 0.65, 0.1, 0.05])[0]
        
    dt_entrega = dt_prevista + timedelta(days=atraso)
    
    # Formatando datas (injetando formatos misturados como sujeira)
    fmt_coleta = dt_coleta.strftime("%Y-%m-%d")
    if random.random() < 0.04:
        fmt_coleta = dt_coleta.strftime("%d/%m/%Y") # Formato brasileiro misturado
        
    fmt_prevista = dt_prevista.strftime("%Y-%m-%d")
    fmt_entrega = dt_entrega.strftime("%Y-%m-%d")
    
    # Injetando outras sujeiras nos registros
    if random.random() < 0.015:
        peso_kg = -abs(peso_kg) # Peso negativo inválido
    if random.random() < 0.02:
        valor_frete = "" # Valor nulo
    if random.random() < 0.01:
        fmt_entrega = "" # Pedido ainda em trânsito ou sem baixa
        
    linha = [id_pedido, id_cliente, id_rota, carga, peso_kg, valor_frete, fmt_coleta, fmt_prevista, fmt_entrega]
    pedidos.append(linha)
    
    # Injetando 2% de pedidos duplicados exatamente iguais
    if random.random() < 0.02:
        pedidos.append(linha)
        
    # ---------------------------------------------------------
    # 3. GERANDO LOGS DE OCORRÊNCIAS (ocorrencias_entrega.json)
    # ---------------------------------------------------------
    # Se houve atraso ou aleatoriamente em 10% das entregas normais
    if atraso > 0 or random.random() < 0.10:
        if transp == "VelozCargas" and atraso > 0:
            motivo = random.choice(["Avaria mecânica na frota", "Atraso na doca de carregamento", "Falha na roteirização"])
        else:
            motivo = random.choice(["Chuva intensa na rodovia", "Destinatário ausente", "Congestionamento", "Fiscalização em posto"])
            
        ocorrencias.append({
            "id_ocorrencia": f"OCR_{len(ocorrencias)+1:06d}",
            "id_pedido": id_pedido,
            "data_registro": (dt_coleta + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%S"),
            "tipo_ocorrencia": motivo,
            "custo_extra_reembolso": round(random.uniform(80.0, 450.0), 2) if atraso > 1 else 0.0,
            "detalhes": {"reportado_por": "app_motorista", "criticidade": "ALTA" if atraso > 2 else "MEDIA"}
        })

with open(f"{OUTPUT_DIR}/pedidos_frete.csv", mode="w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f, delimiter=",")
    writer.writerow(["id_pedido", "id_cliente", "id_rota", "tipo_carga", "peso_kg", "valor_frete", "data_coleta", "data_prevista_entrega", "data_real_entrega"])
    writer.writerows(pedidos)

print(f"Arquivo pedidos_frete.csv gerado com {len(pedidos)} linhas!")

with open(f"{OUTPUT_DIR}/ocorrencias_entrega.json", mode="w", encoding="utf-8") as f:
    json.dump(ocorrencias, f, ensure_ascii=False, indent=2)

print(f"Arquivo ocorrencias_entrega.json gerado com {len(ocorrencias)} registros!")
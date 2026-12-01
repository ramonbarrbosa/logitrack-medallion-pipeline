
# Comentário: Ingestão para camada Bronze (Delta Tables)

from pyspark.sql.functions import col, current_timestamp

# Path
path_pedidos_frete = '/Workspace/Users/ramonl.barbosa@hotmail.com/logitrack-medallion-pipeline/data/raw/pedidos_frete.csv'
path_rota_custo = '/Workspace/Users/ramonl.barbosa@hotmail.com/logitrack-medallion-pipeline/data/raw/rotas_custos.csv'
path_ocorrencias_entrega = '/Workspace/Users/ramonl.barbosa@hotmail.com/logitrack-medallion-pipeline/data/raw/ocorrencias_entrega.json'

# Leitura dos arquivos com esquemas inferidos
df_pedidos_frete = (
    spark.read
    .format('csv')
    .option('sep', ',')
    .option('header', 'true')
    .option('inferSchema', 'true')
    .load(path_pedidos_frete)
    .withColumn("data_ingestao", current_timestamp())
    .withColumn("fonte_arquivo", col("_metadata.file_name"))
)

df_rota_custo = (
    spark.read
    .format('csv')
    .option('sep', ';')
    .option('header', 'true')
    .option('inferSchema', 'true')
    .load(path_rota_custo)
    .withColumn("data_ingestao", current_timestamp())
    .withColumn("fonte_arquivo", col("_metadata.file_name"))
)

df_ocorrencias_entrega = (
    spark.read
    .format('json')
    #.option('head', 'true')
    #.option('inferSchema', 'true')
    .option('multiline', 'true')
    .load(path_ocorrencias_entrega)
    .withColumn("data_ingestao", current_timestamp())
    .withColumn("fonte_arquivo", col("_metadata.file_name"))
)

# Exibir dados e esquema
# display(df_ocorrencias_entrega)
# df_ocorrencias_entrega.printSchema()

# Inserindo os dados no banco
(
df_pedidos_frete.write
    .format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable("engineering.logitrack_bronze.pedidos_frete")
)

(
df_rota_custo.write
    .format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable("engineering.logitrack_bronze.rota_custo")
)

(
df_ocorrencias_entrega.write
    .format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable("engineering.logitrack_bronze.ocorrencias_entrega")
)
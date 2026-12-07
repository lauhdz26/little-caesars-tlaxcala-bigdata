from pathlib import Path
import os
from pyspark.sql import SparkSession
ROOT=Path(__file__).resolve().parents[1]
def session(name):
    os.environ.setdefault('SPARK_LOCAL_IP','127.0.0.1')
    master=os.environ.get('SPARK_MASTER','local[4]')
    builder=(SparkSession.builder.master(master).appName(name)
             .config('spark.sql.shuffle.partitions','16').config('spark.driver.memory','3g')
             .config('spark.sql.session.timeZone','UTC').config('spark.sql.adaptive.enabled','true'))
    if master.startswith('local'):
        builder=(builder.config('spark.driver.host','127.0.0.1')
                 .config('spark.driver.bindAddress','127.0.0.1')
                 .config('spark.hadoop.fs.defaultFS','file:///'))
    spark=builder.getOrCreate()
    spark.sparkContext.setLogLevel('ERROR');return spark

def load(spark,name,layer='raw'):
    return spark.read.parquet(str(ROOT/f'data/{layer}'/name))
def write(df,name,layer='curated',partition=None):
    writer=df.write.mode('overwrite').option('compression','snappy')
    if partition:writer=writer.partitionBy(*partition)
    writer.parquet(str(ROOT/f'data/{layer}'/name))

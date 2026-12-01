import pycurl
import certifi
from io import BytesIO
import urllib
import json
import geopandas as gpd
import pandas as pd
from geoalchemy2.shape import from_shape, to_shape

from backend.database.session import get_engine 
from sqlalchemy import text
from psycopg.types import TypeInfo
from psycopg.types.shapely import register_shapely

from sqlalchemy import table, column, insert, select
from sqlalchemy import Table, Column, Double, Integer, String, ForeignKey
from sqlalchemy.orm import registry
from geoalchemy2 import Geometry


class Tsunami:
  def transform(self, dataframe, sf_df):
    
    #mydf = dataframe.to_crs(4326)

    print(f'crs of tsunami = {dataframe.crs}')
    print(f'crs of sf_df = {sf_df.crs}')
    newdf = dataframe['geometry'].intersection(sf_df['geometry']).to_frame(name="geometry")

    newdf['geometry'] = newdf['geometry'].to_wkb()

    newdf['identifier'] = dataframe['OBJECTID']
    newdf['evacuate'] = dataframe['Evacuate']
    newdf['county'] = dataframe['County']
    newdf['global_id'] = dataframe['GlobalID']
    newdf['shape_length'] = dataframe['Shape__Length']
    newdf['shape_area'] = dataframe['Shape__Area']
     
    return newdf 

class Liquefaction:
  def transform(self, dataframe, sf_df):
    newdf = dataframe['geometry'].intersection(sf_df['geometry'], align=False).to_frame(name="geometry")

    newdf['geometry'] = newdf['geometry'].to_wkb()

    shape_length = dataframe["shape_leng"].astype("string")
    shape_area = dataframe["shape_area"].astype("string")  
    liq = dataframe["liq"].astype("string") 

    temp = shape_length.str.cat(shape_area, "-")
    newdf["identifier"] = temp.str.cat(liq, "-")
    newdf["liq"] = dataframe["liq"]
    
    #"geometry": geoalchemy_multipolygon,
    
    newdf["shape_length"] = dataframe["shape_leng"]
    newdf["shape_area"] = dataframe["shape_area"]

    return newdf

CONFIG = {
  'tsunami': {
    'class': Tsunami(),
    'tableName': 'tsunami_zones',
    'schema': {
      "identifier": Integer(),
      "evacuate": String(1000),
      "county": String(1000),
      "global_id": String(1000),
      "shape_length": Double(),
      "shape_area": Double(),
      "geometry": Geometry(srid=4326)
     },
    'url': "https://services2.arcgis.com/zr3KAIbsRSUyARHG/ArcGIS/rest/services/CA_Tsunami_Hazard_Area/FeatureServer/0/query",
    'params': {
      "where": "County='San Francisco' AND Evacuate='Yes, Tsunami Hazard Area'",
      "outFields": "*",
      "f": "json",
    }
  },
  'liq': {
    'class': Liquefaction(),
    'tableName': 'liquefaction_zones',
    'schema': {
      "identifier": String(255),
      "liq": String(255),
      "shape_length": Double(),
      "shape_area": Double(),
      "geometry": Geometry(srid=4326)
     },
    'url': "https://data.sf.gov/resource/i4t7-35u3.geojson",
  },
  'earthquake': {
    'url': "https://services.arcgis.com/XG15cJAlne2vxtgt/ArcGIS/rest/services/National_Risk_Index_Census_Tracts/FeatureServer/0/query",
    'params': {
      "where": "STCOFIPS=06075",
      "outFields": "TRACTFIPS,ERQK_RISKS,ERQK_RISKR",
      "outSR": 4326,
      "geometryPrecision": 6,
      "f": "geojson" 
    }
  }
}

urls = {}
for k,v in CONFIG.items():
  url = v['url']
  if 'params' in v:
    url_params = urllib.parse.urlencode(v['params'])
    url = v['url'] + '?' + url_params
  urls[k] = url


dataframes = {}

c = pycurl.Curl()
for k,v in urls.items():
  buffer = BytesIO()
  c.setopt(c.URL, v)
  c.setopt(c.WRITEDATA, buffer)
  c.setopt(c.CAINFO, certifi.where())
  c.perform()
  c.reset()

  #body = buffer.getvalue()
  # Body is a byte string.
  # We have to know the encoding in order to print it to a text file
  # such as standard output.
  #resp = body.decode('iso-8859-1')

  #myjson = json.loads(resp)
  buffer.seek(0)
  dataframes[k] = gpd.read_file(buffer)
  print(f'dataframe schema for {k}....')
  dataframes[k].info(verbose=True)
c.close()


for k,v in dataframes.items():
  print(f'numb rows for {k} = {len(v)}')

sf_df = gpd.read_file('/backend/etl/data/sf_boundary.geojson')
print(f'len(sf_df) = {len(sf_df)}')
#sf_df.info(verbose=True)

dataframes['tsunami'] = dataframes['tsunami'].to_crs(4326)
dataframes['liq'] = dataframes['liq'].to_crs(4326)


transformed = {}

for k,v in CONFIG.items():
  if 'class' in v:
    myclass = v['class']
    print(f'transforming for {k}.....')
    transformed[k] = myclass.transform(dataframes[k], sf_df) 

myclass = CONFIG['tsunami']['class']
tsu_df = myclass.transform(dataframes['tsunami'], sf_df)



liqclass = CONFIG['liq']['class']
sf_df = pd.concat([sf_df, sf_df])
print(f'numb rows of sf_df now = {len(sf_df)}')
liq_df = liqclass.transform(dataframes['liq'], sf_df)
print(f'numb rows after liq.transform = {len(liq_df)}')
print(f'liq df schema!!!')
liq_df.info(verbose=True)

#print(f'crs of tsunami = {dataframes["tsunami"].crs}')
#print(f'crs of sf_df = {sf_df.crs}')
#n = dataframes['tsunami']['geometry'].intersection(sf_df['geometry']).to_frame(name="geometry")

#n['geometry'] = n['geometry'].to_wkb()

#n['identifier'] = dataframes['tsunami']['OBJECTID']
#n['evacuate'] = dataframes['tsunami']['Evacuate']
#n['county'] = dataframes['tsunami']['County']
#n['global_id'] = dataframes['tsunami']['GlobalID']
#n['shape_length'] = dataframes['tsunami']['Shape__Length']
#n['shape_area'] = dataframes['tsunami']['Shape__Area']

#n.info(verbose=True)
#print(f'len(n) = {len(n)}')

engine = get_engine()

mapper_registry = registry()

def dothis(ztable, conn, keys, data_iter):
  #mytable = table(
  #  ztable.name
  #)
  mytable = Table(
    ztable.name,
    mapper_registry.metadata,
    Column("identifier", Integer, primary_key=True),
    Column("evacuate", String(1000)),
    Column("county", String(1000)),
    Column("global_id", String(1000)),
    Column("shape_length", Double),
    Column("shape_area", Double),
    Column("geometry", Geometry(srid=4326))
  )

  #for i,k in enumerate(keys):
  #  print(f'{i}... = {k}')
  #  if k != 'index':
  #    mytable.append_column(column(k))

  print(f'type of data_iter in dothis = {type(data_iter)}')
  ind= 1
  for t in data_iter:
    values = dict(tuple(item for item in zip(keys, t) if item[0] != 'index'))
    values['geometry'] = from_shape(values['geometry'], srid=4326)
    
    stmt = insert(mytable).values(values)  
    print(stmt)
    conn.execute(stmt)
    conn.commit()

#mytypes = {
#  "identifier": Integer(),
#  "evacuate": String(1000),
#  "county": String(1000),
#  "global_id": String(1000),
#  "shape_length": Double(),
#  "shape_area": Double(),
#  "geometry": Geometry(srid=4326)
#}


with engine.begin() as connection:
  #tsu_df.to_sql(name='tsunami_zones', con=connection, if_exists='delete_rows', dtype=CONFIG['tsunami']['schema'])
  #liq_df.to_sql(name='liquefaction_zones', con=connection, if_exists='delete_rows', dtype=CONFIG['liq']['schema'])
  for key,df in transformed.items():
    print(f'saving stuff to db for {key}....')
    df.to_sql(name=CONFIG[key]['tableName'], con=connection, if_exists='delete_rows', dtype=CONFIG[key]['schema'])


#with engine.connect() as connection:
#  result = connection.execute(text("select column_name, data_type from information_schema.columns where table_name = 'tsunami_zones'"))
#  for row in result:
#    print("name:", row.column_name)
#    print("type:", row.data_type)
#    print("--------")


#with engine.connect() as connection:
#  result = connection.execute(text("select evacuate, geometry as duh1, ST_AsEWKT(ST_GeomFromWKB(decode(geometry, 'hex'), 4326)) as duh2 from tsunami_zones"))
#  for row in result:
#    print("evacuate:", row.evacuate)
#    print("duh1:", row.duh1)
#    print("duh2:", row.duh2)
#    print("--------")




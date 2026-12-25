# ========================================
# Dockerfile for PostGIS database
# ========================================

# Get the official PostgreSQL 15 image from Docker Hub library.
FROM postgis/postgis:13-3.5 

# Install PostGIS and its PostgreSQL 15 integration.
# (spatial db extension for geographic queries)
#RUN apt-get update \
#    && apt-get install -y --no-install-recommends \
#    postgis postgresql-15-postgis-3 \
#    && rm -rf /var/lib/apt/lists/*

# verify row counts from ETL; only used in the "dbscripts" workflow
COPY verify.sql .

RUN mkdir dbscripts

# Expose the default Postgres port
# Document the default Postgres port (actual port mapping is in compose.yaml).
EXPOSE 5432

# Start the Postgres server. PostGIS is enabled by the init scripts above.
CMD ["postgres"]

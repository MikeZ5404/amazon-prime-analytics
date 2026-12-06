FROM apache/hive:4.0.1
USER root
ADD https://repo.maven.apache.org/maven2/org/postgresql/postgresql/42.7.5/postgresql-42.7.5.jar /opt/hive/lib/postgres.jar
RUN chmod 644 /opt/hive/lib/postgres.jar
COPY prime-entrypoint.sh /opt/hive/prime-entrypoint.sh
RUN chmod 755 /opt/hive/prime-entrypoint.sh
USER hive
ENTRYPOINT ["/opt/hive/prime-entrypoint.sh"]


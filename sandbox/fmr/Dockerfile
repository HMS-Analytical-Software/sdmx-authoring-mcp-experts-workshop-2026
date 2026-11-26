ARG FMR_IMAGE_REPOSITORY=docker.io/sdmxio/fmr
ARG FMR_VERSION=12.5.0
FROM ${FMR_IMAGE_REPOSITORY}:${FMR_VERSION}

ARG SERVER_URL=http://localhost:5000

COPY config/SDMX_IO/FMR/fmr.properties.templ /tmp/fmr.properties.templ
COPY config/tomcat/conf/context.xml /usr/local/tomcat/conf/context.xml
COPY backup/ /opt/backup/

RUN mkdir -p /root/SDMX_IO/FMR /opt/fmr-state \
    && sed -i 's/port="8080"/port="8179"/' /usr/local/tomcat/conf/server.xml \
    && sed "s|\${SERVER_URL}|${SERVER_URL}|g" /tmp/fmr.properties.templ \
    > /root/SDMX_IO/FMR/fmr.properties \
    && chmod 777 /opt/fmr-state

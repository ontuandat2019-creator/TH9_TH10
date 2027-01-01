#!/bin/bash
set -eu
if [ -z "${HADOOP_HOME:-}" ]; then
  hdfs_bin="$(command -v hdfs || true)"
  if [ -n "$hdfs_bin" ]; then
    export HADOOP_HOME="$(dirname "$(dirname "$(readlink -f "$hdfs_bin")")")"
  fi
fi
if [ ! -f "${HADOOP_HOME:-}/etc/hadoop/core-site.xml" ]; then
  for dir in /opt/hadoop /opt/hadoop-* /usr/local/hadoop /usr/local/hadoop-*; do
    if [ -f "$dir/etc/hadoop/core-site.xml" ]; then
      export HADOOP_HOME="$dir"
      break
    fi
  done
fi
export PATH="${HADOOP_HOME:?Cannot locate Hadoop}/bin:$PATH"
export HADOOP_CONF_DIR=/tmp/hd10
mkdir -p "$HADOOP_CONF_DIR"
cp -r "$HADOOP_HOME/etc/hadoop/." "$HADOOP_CONF_DIR/"
cat > "$HADOOP_CONF_DIR/core-site.xml" <<'XML'
<configuration>
  <property><name>fs.defaultFS</name><value>hdfs://hdfs:9000</value></property>
</configuration>
XML
cat > "$HADOOP_CONF_DIR/hdfs-site.xml" <<'XML'
<configuration>
  <property><name>dfs.replication</name><value>1</value></property>
  <property><name>dfs.namenode.name.dir</name><value>file:///store/name</value></property>
  <property><name>dfs.datanode.data.dir</name><value>file:///store/data</value></property>
  <property><name>dfs.datanode.hostname</name><value>hdfs</value></property>
  <property><name>dfs.webhdfs.enabled</name><value>true</value></property>
  <property><name>dfs.permissions.enabled</name><value>false</value></property>
</configuration>
XML
if [ ! -f /store/name/current/VERSION ]; then
  hdfs namenode -format -nonInteractive
fi
hdfs datanode &
exec hdfs namenode

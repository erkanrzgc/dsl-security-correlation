rule multiple_destination_ports {
    source suricata_eve;
    detect unique(suricata_eve.flow, dst_port) >= 3;
    in 60s;
    by src_ip;
    then alert "Connections to multiple destination ports";
}

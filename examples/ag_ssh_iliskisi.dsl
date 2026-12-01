rule network_and_ssh {
    source linux_auth, suricata_eve;
    detect all(linux_auth.auth_failure, suricata_eve.alert);
    in 60s;
    by src_ip;
    then alert "Network alert and SSH failure from the same IP";
}

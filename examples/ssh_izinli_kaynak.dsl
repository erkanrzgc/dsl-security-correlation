rule allowed_source {
    source linux_auth;
    detect count(linux_auth.auth_failure) >= 5;
    in 60s;
    by src_ip;
    except src_ip in ["203.0.113.50"];
    then alert "Repeated SSH failures outside the allowlist";
}

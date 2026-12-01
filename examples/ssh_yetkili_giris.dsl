rule privileged_login {
    source linux_auth;
    detect linux_auth.auth_success where username == "root";
    in 60s;
    by src_ip;
    then alert "Privileged SSH login";
}

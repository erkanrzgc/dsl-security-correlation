rule multiple_usernames {
    source linux_auth;
    detect unique(linux_auth.auth_failure, username) >= 3;
    in 60s;
    by src_ip;
    then alert "Failed SSH logins for multiple users";
}

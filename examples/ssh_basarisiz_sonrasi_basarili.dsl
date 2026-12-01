rule success_after_failures {
    source linux_auth;
    detect sequence(linux_auth.auth_failure, linux_auth.auth_success) >= 2;
    in 60s;
    by src_ip;
    then alert "Successful SSH login after repeated failures";
}

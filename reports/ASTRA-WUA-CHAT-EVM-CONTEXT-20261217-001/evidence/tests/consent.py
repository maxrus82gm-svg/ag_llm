"""Verify old approval cannot acquire the broader context policy. No real account."""
from dataclasses import replace
from pathlib import Path
import tempfile
from test_web_alarm_api_model_diagnostics import NativeDiagnostics
from web_alarm.standard_live import standard_approval, save_standard_consent, read_standard_consent, standard_credentials
from ordinary_chat_service import PreSendDenied

assert __debug__
c=NativeDiagnostics()
c.setUp()
try:
    assert Path(c.root).resolve().is_relative_to(Path(tempfile.gettempdir()).resolve())
    current=standard_approval()
    old=replace(current,max_request_bytes=4096,
                contracts=tuple(replace(x,use_catalog_window=False) for x in current.contracts))
    consent=save_standard_consent(c.root,c.wid,old,credential=standard_credentials())
    assert read_standard_consent(c.root,c.wid,old)==consent
    try:
        c.service._open_standard_session()
    except PreSendDenied as err:
        assert str(err)=='consent_policy_changed'
    else:
        raise AssertionError('broader authorization without consent')
    assert not c.posts and not c.service._factory._session
    print('PASS old policy rejected, zero inference')
    current_revision=c.grant()
    assert current_revision!=consent['salt']
    c.close()
    assert c.service._connection_state()[0]=='RESTORE_REQUIRED'
    assert read_standard_consent(c.root,c.wid,current)['salt']==current_revision
    assert not c.posts
    print('PASS only explicit synthetic approval renews profile, zero inference')
finally:
    c.doCleanups()

"""Ephemeral transcript handoff between the external browser and an editor draft."""
import secrets
import threading
import time
import webbrowser

_sessions = {}
_lock = threading.Lock()


def exchange(action, data, origin):
    now = time.monotonic()
    with _lock:
        for key in list(_sessions):
            if now - _sessions[key]['read'] > 60:
                del _sessions[key]
        if action == 'open':
            key = secrets.token_urlsafe(24)
            _sessions[key] = dict(read=now, written=now, text='', interim='', state='waiting', error='')
        else:
            key = data.get('key')
            s = _sessions.get(key)
            if s is None:
                raise ValueError('Dictation has closed in the editor.')
            if action == 'read':
                s['read'] = now
                if s['state']=='listening' and now-s['written']>90:
                    s.update(state='ended',error='The browser microphone disconnected.')
                return {k:s[k] for k in ('text','interim','state','error')}
            if action == 'close':
                del _sessions[key]
                return {}
            if action != 'write' or data.get('state') not in ('waiting','listening','ended'):
                raise ValueError('Invalid microphone update.')
            for field,limit in [('text',12000),('interim',12000),('error',300)]:
                if not isinstance(data.get(field),str) or len(data[field]) > limit:
                    raise ValueError('Invalid transcript.')
            if s['state']!='ended':
                s.update({k:data[k] for k in ('text','interim','state','error')})
                s['written']=now
            return {}
    url = origin + '/microphone.html#' + key
    webbrowser.open_new_tab(url)
    return {'key':key,'url':url}

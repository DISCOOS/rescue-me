"""Run in the isolated lab with PHP 8.4 and Chromium."""
import subprocess, tempfile, pathlib, socket, urllib.request, sys
from playwright.sync_api import sync_playwright
root = pathlib.Path(__file__).resolve().parents[2]
with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
    src = pathlib.Path(tmp)/'src'
    archive = subprocess.check_output(['git','archive',sys.argv[1] if len(sys.argv)>1 else 'HEAD','src'],cwd=root)
    subprocess.run(['tar','xf','-','-C',tmp],input=archive,check=True)
    (src/'min/cache').mkdir(exist_ok=True)
    (src/'config.minify.php').write_bytes((src/'config.minify.tpl.php').read_bytes())
    (src/'config.php').write_text("""<?php define('APP_URI','/'); function get_rescueme_install(){return '{"app":{"url":"/"},"admin":{"url":"/admin/"}}';}""")
    login = subprocess.check_output(['/workspace/runtime/php','-d','short_open_tag=1','-r',
        """foreach (['LOGIN','EMAIL','PASSWORD','CAPSLOCK_IS_ON','DONT_HAVE_AN_ACCOUNT','SIGN_UP_HERE','FORGOT_YOUR_PASSWORD'] as $name) define($name,$name);
        define('ADMIN_URI','/admin/');
        include 'admin/gui/logon.gui.php';"""],cwd=src,text=True)
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        addr='127.0.0.1:'+str(sock.getsockname()[1])
    server=subprocess.Popen(['/workspace/runtime/php','-d','display_errors=0','-S',addr,'-t',str(src)],stderr=subprocess.DEVNULL)
    try:
        browser=pw.chromium.launch(executable_path='/usr/bin/chromium')
        for group in ['index','admin']:
            page=browser.new_page()
            errors=[]
            page.on('pageerror',lambda e:errors.append(str(e)))
            (src/'fixture.html').write_text('<!doctype html>')
            page.goto('http://'+addr+'/fixture.html')
            page.route('**/*',lambda r:r.abort())
            page.route('**/translate.json.php*',lambda r:r.fulfill(json={}))
            page.route('**/positions*',lambda r:r.fulfill(json=[{'acc':7}]))
            page.set_content(login + '<div id="modal" class="modal"></div>')
            js=urllib.request.urlopen('http://'+addr+'/min/?g='+group+'.js').read().decode()
            page.add_script_tag(content=js)
            page.wait_for_timeout(400)
            print(group, errors,flush=True)
            result=page.evaluate('''() => {
                const result=[$.fn.jquery];
                $('#modal').modal('show');result.push($('#modal').hasClass('in'));$('#modal').modal('hide');
                if($.fn.validate){
                    $('form').validate();result.push($('form').valid());
                    $('[name=username]').val('invalid');$('[name=password]').val('synthetic');
                    result.push($('#logon').valid());
                    $('[name=username]').val('test@example.org');result.push($('#logon').valid());
                }
                return result
            }''')
            assert result[1:] == ([True,False,False,True] if group=='admin' else [True]),result
            if group=='admin':
                assert page.evaluate("!!$('#logon').data('validator') && !!$('#logon input:first').data('popover')")
                page.evaluate("""() => {
                    window.submissions = 0;
                    $('#logon').on('submit.test', event => {
                        if (!event.isDefaultPrevented()) window.submissions++;
                        event.preventDefault();
                    });
                }""")
                for password, expected in [('', 0), ('synthetic', 1)]:
                    page.locator('#logon input[type=password]').fill(password)
                    page.locator('#logon button[type=submit]').click(timeout=2000)
                    assert page.evaluate('window.submissions') == expected
                assert page.evaluate("typeof $.ui !== 'undefined'") == ('jquery.ui-custom' in (src/'config.minify.php').read_text())
                page.evaluate("""() => {
                    $('<a id="setting">test</a>').appendTo('body').editable({type:'text',mode:'inline'}).editable('show');
                }""")
                page.locator('.editable-input input').fill('changed',timeout=2000)
                page.locator('.editable-submit').click(timeout=2000)
                page.wait_for_function("document.querySelector('#setting').textContent==='changed'",timeout=2000)
                assert page.evaluate("""() => new Promise(resolve => {
                    let count=0;
                    R.longFetch('/positions',data=>count=data[0].acc,{num:0},1000,()=>resolve(count));
                })""")==7
            assert not errors,errors
            print('PASS',group,result)
            page.close()
        browser.close()
    finally:
        server.terminate()
        server.wait()

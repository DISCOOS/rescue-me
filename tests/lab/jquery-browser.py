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
        # Render the actual public templates with local labels and synthetic responses.
        import re
        labels = {'DOMAIN_ADMIN','LAST_N_DAYS'}
        for template in ['index.php','gui/about.gui.php','gui/insights.gui.php']:
            labels.update(re.findall(r'<\?=\s*([A-Z_]+)', (src/template).read_text()))
        with (src/'config.php').open('a') as config:
            config.write("""
define('ADMIN_URI','/admin/');

define('APP_URL','/');
function set_system_locale($domain){}
function isset_get($data,$key,$default){return $data[$key] ?? $default;}
function insert_insights($type,$name,$days){include 'gui/insights.gui.php';}
$_SESSION=['logon'=>isset($_GET['signed'])];
""")
            for label in sorted(labels-{'ADMIN_URI','APP_URI','APP_URL'}):
                config.write(f"define('{label}','{label}');\n")
        origin='http://'+addr
        for width in [390,1280]:
            public=browser.new_page(viewport={'width':width,'height':850})
            public.set_default_timeout(3500)
            failures=[]
            public.on('pageerror',lambda e:failures.append(str(e)))
            def serve(route):
                url=route.request.url
                if not url.startswith(origin+'/'):
                    return route.abort()
                path=url.split('?')[0].split('/')[-1]
                states=['no_response','no_location','located','attainable','total']
                series={k:[{'cum':1},{'cum':2}] for k in states}
                if path=='logout':
                    return route.fulfill(status=200,body='Logged out')
                if path=='stats.php':
                    return route.fulfill(json={'trace':{'counts':{'total':10},'ratios':dict.fromkeys(states,0.5)}})
                if path=='ranks.php':
                    return route.fulfill(json={'trace':{'best':1,'users':{'1':{'success':0.6}}}})
                if path=='trends.php':
                    return route.fulfill(json={'trace':{'counts':series,'ratios':series}})
                if path=='translate.json.php':
                    return route.fulfill(json={})
                if path in ('index.js','index.css'):
                    return route.fulfill(response=public.request.get(origin+'/min/?g='+path))
                return route.continue_()
            public.route('**/*',serve)
            public.goto(origin+'/index.php')
            assert public.locator('#confirm').count()==0
            public.goto(origin+'/index.php?signed=1')
            public.wait_for_function("document.querySelector('#s_total').textContent.trim()==='10'")
            assert public.evaluate("typeof $.fn.modal === 'undefined'")
            assert public.locator('[rel=tooltip]').count()==4
            public.wait_for_function("document.querySelectorAll('.sparkline path').length > 0")
            for trigger in public.locator('[rel=tooltip]').all():
                trigger.focus()
                public.locator('[role=tooltip]').wait_for()
                assert public.locator('[role=tooltip]').inner_text().strip()
                trigger.press('Escape')
                assert public.locator('[role=tooltip]').count()==0
            for action in ['Escape','button.btn','.close']:
                public.click('#logout a')
                public.locator('#confirm').wait_for()
                assert public.locator('#confirm a').get_attribute('href')=='/admin/logout'
                if action=='Escape':
                    public.keyboard.press('Escape')
                else:
                    public.click('#confirm '+action)
                public.locator('#confirm').wait_for(state='hidden')
            public.click('#logout a')
            public.click('#confirm a')
            public.wait_for_url(origin+'/admin/logout')
            assert not failures,failures
            print('PASS public',width)
            public.close()
        for group in ['admin']:
            page=browser.new_page()
            errors=[]
            page.on('pageerror',lambda e:errors.append(e.stack))
            (src/'fixture.html').write_text('<!doctype html>')
            page.goto('http://'+addr+'/fixture.html')
            page.route('**/*',lambda r:r.abort())
            page.route('**/translate.json.php*',lambda r:r.fulfill(json={}))
            page.route('**/positions*',lambda r:r.fulfill(json=[{'acc':7}]))
            page.set_content(login + """
                <div class="dropdown"><button data-toggle="dropdown">Menu</button>
                    <ul class="dropdown-menu"><li><a href="#">Item</a></li></ul></div>
                <ul class="nav nav-tabs"><li class="active"><a data-toggle="tab" href="#one">One</a></li>
                    <li><a data-toggle="tab" href="#two">Two</a></li></ul>
                <div class="tab-content"><div class="tab-pane active" id="one">First</div>
                    <div class="tab-pane" id="two">Second</div></div>
                <button data-toggle="modal" data-target="#modal">Open</button>
                <div id="modal" class="modal hide" tabindex="-1"><button data-dismiss="modal">Close</button></div>
            """)
            page.add_style_tag(content=urllib.request.urlopen('http://'+addr+'/min/?g=admin.css').read().decode())
            js=urllib.request.urlopen('http://'+addr+'/min/?g='+group+'.js').read().decode()
            page.add_script_tag(content=js)
            page.wait_for_timeout(400)
            page.set_default_timeout(3000)
            # Settings and statistics fragments can arrive after initial page setup.
            controls = subprocess.check_output(['/workspace/runtime/php','-d','short_open_tag=1','-r',
                """foreach (['RATIOS_PER_STATE','RATIOS','TOTALS'] as $key) define($key,$key);
                include 'gui/insights.controls.gui.php';"""],cwd=src,text=True)
            page.evaluate("""html => {
                const panel = document.createElement('section');
                panel.id = 'stats';
                panel.innerHTML = html;
                document.body.append(panel);
                panel.onclick = event => {
                    window.destination = event.target.closest('a').getAttribute('href');
                    event.preventDefault();
                };
            }""", controls)
            active = page.locator('#stats .btn.active')
            assert active.all_text_contents() == ['90d', 'RATIOS']
            for label, destination, expected in [
                ('30d', '?name=ratios&days=30', ['30d','RATIOS']),
                ('30d', '?name=ratios&days=30', ['30d','RATIOS']),
                ('TOTALS', '?name=counts&days=90', ['30d','TOTALS'])
            ]:
                page.locator('#stats').get_by_text(label, exact=True).click()
                assert active.all_text_contents() == expected
                assert page.evaluate('window.destination') == destination
            print('PASS independent statistics controls and link targets')
            page.click('[data-toggle=dropdown]')
            assert page.is_visible('.dropdown-menu')
            page.click(".dropdown-menu a")
            page.click('a[href="#two"]')
            assert not page.is_visible('.dropdown-menu')
            assert page.is_visible('#two') and not page.is_visible('#one')
            # Exercise the real settings markup and AJAX handler with synthetic responses.
            template = (src/'admin/gui/setup.gui.php').read_text()
            markup = template[template.index('<ul id="tabs"'):template.index('<script>')]
            markup = re.sub(r'<[?].*?[?]>', '', markup)
            page.route('**/fixture.html?name=*', lambda r: r.fulfill(
                content_type='text/plain', body=r.request.url.split('name=')[1]))
            page.evaluate("""html => {
                document.body.insertAdjacentHTML('beforeend', html);
                location.hash = 'design';
                R.tabs('tabs');
            }""", markup)
            for tab in ['design','maps','general']:
                if tab != 'design':
                    page.click('#tabs a[href="#'+tab+'"]')
                page.wait_for_function("""id => location.hash === '#' + id &&
                    document.querySelector('#tabs li.active a').hash === '#' + id &&
                    document.getElementById(id).textContent === id""", arg=tab)
                assert page.is_visible('#'+tab) and page.is_visible('#two')
            print('PASS settings deep link, AJAX and independent tab groups')
            for escape in (True, False):
                page.click('[data-target="#modal"]')
                page.wait_for_selector('#modal.in')
                if escape:
                    page.keyboard.press('Escape')
                else:
                    page.click('[data-dismiss=modal]')
                page.wait_for_selector('#modal', state='hidden')
                assert not page.locator('.modal-backdrop').count()
            print('PASS admin dropdown, tabs and modal dismissal')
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
                from urllib.parse import parse_qs
                posts = []
                def save(route):
                    data = parse_qs(route.request.post_data)
                    posts.append(data)
                    if len(posts) == 1:
                        route.fulfill(status=400, body='Invalid')
                    else:
                        route.fulfill(json={'value':'32','text':'32'})
                page.route('**/save', save)
                page.route('**/options', lambda r:r.fulfill(json=[{'value':0,'text':'Zero'},{'value':1,'text':'One'}]))
                page.evaluate("""() => {
                    for (const type of ['text','select','checklist']) {
                        $('<a class="property-editor" href="#">').attr({
                            id:type,'data-type':type,'data-value':'0','data-pk':type,
                            'data-source':'/options','data-url':'/save','data-save':'Save',
                            'data-cancel':'Cancel','data-error':'Failed'
                        }).text('Zero').appendTo('body');
                    }
                }""")
                page.set_default_timeout(2500)
                page.click('#text')
                page.fill('.property-form input','bad')
                page.click('.property-form button[type=submit]')
                page.get_by_text('Failed',exact=True).wait_for()
                page.keyboard.press('Escape')
                assert page.inner_text('#text')=='Zero'
                page.click('#text')
                page.fill('.property-form input','32')
                page.press('.property-form input','Enter')
                page.wait_for_function("document.querySelector('#text').textContent==='32'")
                page.click('#select')
                page.select_option('.property-form select','1')
                page.click('.property-form button[type=submit]')
                page.click('#checklist')
                page.check('.property-form input[value="1"]')
                page.click('.property-form button[type=submit]')
                page.wait_for_selector('.property-form',state='detached')
                assert len(posts)==4 and posts[2]['value']==['1'] and posts[3]['value[]']==['0','1']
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

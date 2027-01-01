"""Install the dashboard in a disposable, socket-only MySQL 8.4 lab."""
import hashlib
from pathlib import Path
import re
import subprocess

root = Path(__file__).resolve().parents[3]
entries = ('ui_stats84_get','ui_stats_get','ui_trend_get')

def candidate(ddl):
    # Only the ungrouped dashboard consumes this variant, reading sum.
    # ANY_VALUE preserves permissive grouping. The users metric is unreliable.
    ddl = ddl.replace(' AS row,',' AS `row`,').replace(' as rows,',' as `rows`,')
    ddl = ddl.replace('trend_get','ui_trend_get')
    block = ddl[ddl.index('    CREATE PROCEDURE stats_get'):ddl.index('    DROP PROCEDURE IF EXISTS trend_list')]
    return ddl.replace(block, block.replace('stats_get','ui_stats_get') +
                       block.replace('stats_get','ui_stats84_get').replace('M.user_id as user_id','ANY_VALUE(M.user_id) as user_id'))

def install(db):
    if not re.fullmatch(r'rescueme|dashboard_[a-f0-9]{10}',db):
        raise ValueError('Unexpected lab schema')

    def sql(query):
        return subprocess.check_output(['bash',root/'tests/lab/sql','84',db],
                                       input=query,text=True,timeout=45).strip()

    if sql('SELECT @@datadir,@@skip_networking,LEFT(VERSION(),4)') != f'{Path.cwd()}/data84/\t1\t8.4.':
        raise RuntimeError('Expected local socket lab')
    owner = 'report_' + db
    account = f"'{owner}'@'localhost'"
    ddl = candidate((root/'src/db/migrations/create_trend_procs.sql').read_text())
    ddl = re.sub(r'^    DROP (TRIGGER|FUNCTION|PROCEDURE) IF EXISTS \w+;', '', ddl, flags=re.M)
    ddl = re.sub(r'^    CREATE (TRIGGER|FUNCTION|PROCEDURE) ',rf'    CREATE DEFINER={account} \1 ',ddl,flags=re.M)
    digest = hashlib.sha256(ddl.encode()).hexdigest()
    marker = Path('.installed-'+db)
    scope = db.replace('_',r'\_')
    def inventory():
        return sql("""SELECT routine_name,CONCAT(definer,security_type,routine_comment),sql_mode,SHA2(routine_definition,256)
        FROM information_schema.routines WHERE routine_schema=DATABASE()
        UNION ALL SELECT trigger_name,definer,sql_mode,SHA2(action_statement,256)
        FROM information_schema.triggers WHERE trigger_schema=DATABASE() ORDER BY 1""")
    current = inventory()
    if marker.exists():
        if marker.read_text() != digest+'\n'+current:
            raise RuntimeError('Routine drift. Stop and review the lab.')
        return False
    if current or sql("SELECT COUNT(*) FROM information_schema.tables WHERE table_schema=DATABASE() AND table_name IN ('trends','trend_ts')") != '0':
        raise RuntimeError('Refusing to replace existing dashboard objects')
    sql(f"""CREATE USER {account} ACCOUNT LOCK;
    GRANT SELECT,INSERT,UPDATE,DELETE,CREATE,DROP,CREATE VIEW,EXECUTE,TRIGGER
    ON `{scope}`.* TO {account};""")
    sql(ddl)
    current = inventory()
    if len(current.splitlines()) != 21 or any(name+'\t' not in current for name in entries):
        raise RuntimeError('Incomplete dashboard installation')
    if db == 'rescueme':
        for entry in entries:
            sql(f'GRANT EXECUTE ON PROCEDURE rescueme.{entry} TO synthetic@localhost')
    marker.write_text(digest+'\n'+current)
    return True

if __name__ == '__main__':
    if install('rescueme'):
        print('installed')
    else:
        print('unchanged')

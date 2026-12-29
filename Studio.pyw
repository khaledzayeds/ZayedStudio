def launch():
    import sys,os,traceback
    from pathlib import Path
    root=Path(__file__).resolve().parent
    os.chdir(root)
    sys.path[:0]=[str(root),str(root/'P2'),str(root/'Engine'),str(root/'Tests')]
    test='--test' in sys.argv
    out,err=sys.stdout,sys.stderr
    log=open(root/'Tests'/('desktop-test.log' if test else 'desktop.log'),'w',encoding='utf8',buffering=1)
    sys.stdout=sys.stderr=log
    try:
        print('START Zayed Studio')
        import zayed_desktop as studio
        print('CAD GUI',studio.A.GuiUp)
        return studio.main(test)
    except Exception:traceback.print_exc();return 1
    finally:
        sys.stdout,sys.stderr=out,err
        log.close()
raise SystemExit(launch())

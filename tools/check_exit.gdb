set pagination off
set confirm off
set print thread-events off
break exit
run /tmp/game
python
threads = gdb.selected_inferior().threads()
if gdb.selected_thread().num != 1 or len(threads) != 1 or int(gdb.parse_and_eval("rt_window")):
    gdb.execute("info threads")
    raise gdb.GdbError("Выход до завершения потоков или закрытия окна")
end
continue
if $_exitcode != 0
  quit 1
end

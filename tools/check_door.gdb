# Запуск в контейнере sh4nx-linux: gdb -q -batch -x /src/tools/check_door.gdb /src/build/linux/sh4
# Монтировать каталог карты с sh4.exe как /game. Используется только память процесса.
set pagination off
set confirm off
break xbe_entry_point
run /game
set $mem = (char *)g_xbox_mem_offset

# Проверяем обе ветви выбора масштаба камеры до запуска игрового цикла.
set {unsigned char}($mem+0x1091af0) = 0
call (void)sub_0041D600()
if g_fp_stack[g_fp_top] != 0.78125
  quit 1
end
set {unsigned char}($mem+0x1091af0) = 2
call (void)sub_0041D600()
if g_fp_stack[g_fp_top] != (double)(float)0.5825
  quit 1
end

# Один объект в очереди. ESI, EAX и адрес обработчика взяты из лога Switch.
set {unsigned int}($mem+0x10a0930) = 1
set {unsigned int}($mem+0x1093b00) = 0x11bf2b0
set {unsigned int}($mem+0x11bf2b0+0x41c) = 0x1095300
set {unsigned int}($mem+0x1095300+0x1c) = 0x4f0fc0
break sub_0055CFC0
commands
silent
printf "Достигнут обработчик 0055CFC0, возврат %08X\n", *(unsigned int*)($mem+g_esp)
if *(unsigned int*)($mem+g_esp) == 0x52b113
  quit 0
end
quit 1
end
set $pc = sub_0052B0E0
continue
quit 1

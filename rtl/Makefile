# SNN RTL Simulation Makefile
# ============================

# 시뮬레이터 (iverilog 사용)
IVERILOG = iverilog
VVP = vvp

# 소스 파일
RTL_SRC = snn_top.v
TB_SRC = tb_snn.v

# 출력 파일
SIM_OUT = snn_sim
VCD_OUT = snn_tb.vcd

# 기본 타겟
all: sim

# 컴파일
compile: $(RTL_SRC) $(TB_SRC)
	$(IVERILOG) -o $(SIM_OUT) $(TB_SRC) $(RTL_SRC)

# 시뮬레이션 실행
sim: compile
	$(VVP) $(SIM_OUT)

# 파형 보기 (gtkwave)
wave: sim
	gtkwave $(VCD_OUT) &

# 정리
clean:
	rm -f $(SIM_OUT) $(VCD_OUT)

# 도움말
help:
	@echo "사용법:"
	@echo "  make          - 컴파일 및 시뮬레이션 실행"
	@echo "  make compile  - 컴파일만"
	@echo "  make sim      - 시뮬레이션 실행"
	@echo "  make wave     - 파형 뷰어 실행 (gtkwave)"
	@echo "  make clean    - 생성 파일 삭제"

.PHONY: all compile sim wave clean help


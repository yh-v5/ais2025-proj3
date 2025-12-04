/*
 * SNN Testbench - Python 결과와 비교 검증
 * ========================================
 * 
 * Python에서 생성한 hex 파일을 로드하여
 * RTL 결과와 cycle-by-cycle 비교.
 * 
 * 검증 항목:
 * 1. 매 패턴의 winner가 Python과 동일한가?
 * 2. 각 epoch 후 strength가 Python과 동일한가?
 * 
 * Author: HW-SW Co-design Project
 */

`timescale 1ns / 1ps

module tb_snn;

// ============================================================
// 파라미터
// ============================================================
localparam CLK_PERIOD = 10;         // 10ns = 100MHz
localparam N_PATTERNS = 160;        // 총 패턴 수
localparam N_EPOCHS = 10;
localparam PATTERNS_PER_EPOCH = 16;

// ============================================================
// 신호 선언
// ============================================================
reg         clk;
reg         rst_n;
reg         start;
reg         train_en;
reg  [3:0]  x_in;
wire [1:0]  winner_out;
wire        done;

// 테스트 데이터
reg [3:0]  input_sequence [0:N_PATTERNS-1];
reg [1:0]  expected_winner [0:N_PATTERNS-1];
reg [2:0]  expected_strength [0:10][0:63];  // epoch 0~10

// 카운터
integer pattern_cnt;
integer epoch_cnt;
integer error_cnt;
integer i, j, k;

// ============================================================
// DUT 인스턴스
// ============================================================
snn_top dut (
    .clk        (clk),
    .rst_n      (rst_n),
    .start      (start),
    .train_en   (train_en),
    .x_in       (x_in),
    .winner_out (winner_out),
    .done       (done)
);

// ============================================================
// 클럭 생성
// ============================================================
initial begin
    clk = 0;
    forever #(CLK_PERIOD/2) clk = ~clk;
end

// ============================================================
// 테스트 데이터 로드
// ============================================================
initial begin
    // 입력 시퀀스 로드
    $readmemh("../outputs/training_log/hex/input_sequence.hex", input_sequence);
    
    // 예상 winner 시퀀스 로드
    $readmemh("../outputs/training_log/hex/winner_sequence.hex", expected_winner);
    
    // 각 epoch의 strength 로드
    $readmemh("../outputs/training_log/hex/strength_epoch00.hex", expected_strength[0]);
    $readmemh("../outputs/training_log/hex/strength_epoch01.hex", expected_strength[1]);
    $readmemh("../outputs/training_log/hex/strength_epoch02.hex", expected_strength[2]);
    $readmemh("../outputs/training_log/hex/strength_epoch03.hex", expected_strength[3]);
    $readmemh("../outputs/training_log/hex/strength_epoch04.hex", expected_strength[4]);
    $readmemh("../outputs/training_log/hex/strength_epoch05.hex", expected_strength[5]);
    $readmemh("../outputs/training_log/hex/strength_epoch06.hex", expected_strength[6]);
    $readmemh("../outputs/training_log/hex/strength_epoch07.hex", expected_strength[7]);
    $readmemh("../outputs/training_log/hex/strength_epoch08.hex", expected_strength[8]);
    $readmemh("../outputs/training_log/hex/strength_epoch09.hex", expected_strength[9]);
    $readmemh("../outputs/training_log/hex/strength_epoch10.hex", expected_strength[10]);
end

// ============================================================
// 메인 테스트
// ============================================================
initial begin
    // 초기화
    rst_n = 0;
    start = 0;
    train_en = 1;
    x_in = 0;
    pattern_cnt = 0;
    epoch_cnt = 0;
    error_cnt = 0;
    
    // 리셋
    #(CLK_PERIOD * 5);
    rst_n = 1;
    #(CLK_PERIOD * 2);
    
    $display("============================================================");
    $display("SNN Testbench - Python vs Verilog RTL Verification");
    $display("============================================================");
    $display("Total patterns: %d", N_PATTERNS);
    $display("Epochs: %d, Patterns/Epoch: %d", N_EPOCHS, PATTERNS_PER_EPOCH);
    $display("============================================================");
    
    // 초기 strength 검증 (epoch 0)
    check_strength(0);
    
    // 모든 패턴 실행
    for (pattern_cnt = 0; pattern_cnt < N_PATTERNS; pattern_cnt = pattern_cnt + 1) begin
        // 입력 설정
        x_in = input_sequence[pattern_cnt];
        
        // 패턴 시작
        @(posedge clk);
        start = 1;
        @(posedge clk);
        start = 0;
        
        // done 대기
        wait(done == 1);
        @(posedge clk);
        
        // Winner 검증
        if (winner_out !== expected_winner[pattern_cnt]) begin
            $display("[ERROR] Pattern %3d: x=%X, winner=%d, expected=%d",
                     pattern_cnt, x_in, winner_out, expected_winner[pattern_cnt]);
            error_cnt = error_cnt + 1;
        end else begin
            // $display("[OK] Pattern %3d: x=%X, winner=%d", 
            //          pattern_cnt, x_in, winner_out);
        end
        
        // Epoch 경계에서 strength 검증
        if ((pattern_cnt + 1) % PATTERNS_PER_EPOCH == 0) begin
            epoch_cnt = (pattern_cnt + 1) / PATTERNS_PER_EPOCH;
            $display("");
            $display("=== Epoch %d Complete ===", epoch_cnt);
            check_strength(epoch_cnt);
        end
        
        @(posedge clk);
    end
    
    // 결과 출력
    $display("");
    $display("============================================================");
    $display("Verification Complete!");
    $display("============================================================");
    $display("Total patterns: %d", N_PATTERNS);
    $display("Winner errors:  %d", error_cnt);
    if (error_cnt == 0)
        $display("RESULT: ALL PASS!");
    else
        $display("RESULT: FAIL");
    $display("============================================================");
    
    #(CLK_PERIOD * 10);
    $finish;
end

// ============================================================
// Strength 비교 태스크
// ============================================================
task check_strength;
    input integer epoch;
    integer idx;
    integer strength_errors;
begin
    strength_errors = 0;
    
    for (idx = 0; idx < 64; idx = idx + 1) begin
        if (dut.strength_mem[idx] !== expected_strength[epoch][idx]) begin
            $display("[ERROR] Epoch %d, strength[%d]: RTL=%d, Expected=%d",
                     epoch, idx, dut.strength_mem[idx], expected_strength[epoch][idx]);
            strength_errors = strength_errors + 1;
            error_cnt = error_cnt + 1;
        end
    end
    
    if (strength_errors == 0)
        $display("[OK] Epoch %d: All strength values match", epoch);
    else
        $display("[FAIL] Epoch %d: %d strength mismatches", epoch, strength_errors);
end
endtask

// ============================================================
// VCD 덤프 (파형 확인용)
// ============================================================
initial begin
    $dumpfile("snn_tb.vcd");
    $dumpvars(0, tb_snn);
end

// ============================================================
// 타임아웃
// ============================================================
initial begin
    #(CLK_PERIOD * 100000);
    $display("[TIMEOUT] Simulation exceeded time limit");
    $finish;
end

endmodule


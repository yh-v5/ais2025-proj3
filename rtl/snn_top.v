/*
 * SNN Top Module - STDP + WTA SNN for Self-Organization
 * ======================================================
 * 
 * 1D 스칼라 입력(0~15) → unary 인코딩 → LIF 뉴런 → WTA → STDP
 * 
 * 파라미터:
 *   - N_INPUT = 16, N_OUTPUT = 4
 *   - STRENGTH: 3-bit (0~7)
 *   - V_MEM: 4-bit (0~15)
 *   - T_STEPS = 8
 *   - T_W = 2 (weight bit threshold)
 * 
 * FSM: IDLE → INJECT (8 cycles) → WTA → STDP → DONE
 * 
 * Author: HW-SW Co-design Project
 */

module snn_top (
    input  wire        clk,
    input  wire        rst_n,
    
    // 제어 신호
    input  wire        start,       // 패턴 시작
    input  wire        train_en,    // 1: STDP 활성화, 0: 추론만
    input  wire [3:0]  x_in,        // 입력 스칼라 (0~15)
    
    // 출력
    output reg  [1:0]  winner_out,  // winner 뉴런 인덱스 (0~3)
    output reg         done         // 패턴 처리 완료
);

// ============================================================
// 파라미터
// ============================================================
localparam N_INPUT  = 16;
localparam N_OUTPUT = 4;
localparam T_STEPS  = 8;
localparam T_W      = 3'd2;         // weight bit threshold
localparam DELTA_LTP = 3'd1;        // LTP 증가량
localparam STRENGTH_MAX = 3'd7;

// FSM 상태
localparam S_IDLE   = 3'd0;
localparam S_INJECT = 3'd1;
localparam S_WTA    = 3'd2;
localparam S_STDP   = 3'd3;
localparam S_DONE   = 3'd4;

// ============================================================
// 내부 레지스터
// ============================================================

// FSM
reg [2:0] state, state_next;
reg [3:0] t_cnt;                    // time step counter (0~7)

// Weight strength: 4 뉴런 × 16 입력 = 64개의 3-bit 값
// strength[j][i] = strength_mem[j*16 + i]
reg [2:0] strength_mem [0:63];

// 막전위: 4 뉴런
reg [3:0] v_mem [0:3];

// 입력 래치
reg [3:0] x_reg;

// WTA 결과
reg [1:0] winner_reg;
reg [3:0] max_v;

// ============================================================
// 초기화 (시뮬레이션용 - 합성 시 제거)
// ============================================================
integer init_idx;
initial begin
    for (init_idx = 0; init_idx < 64; init_idx = init_idx + 1) begin
        strength_mem[init_idx] = 3'd1;  // 기본값
    end
    // 대칭 깨기: 뉴런 j의 담당 구간 [j*4, (j+1)*4)에서 t_w로 설정
    // 뉴런 0: index 0~3
    strength_mem[0]  = T_W; strength_mem[1]  = T_W;
    strength_mem[2]  = T_W; strength_mem[3]  = T_W;
    // 뉴런 1: index 4~7 (offset 16)
    strength_mem[20] = T_W; strength_mem[21] = T_W;
    strength_mem[22] = T_W; strength_mem[23] = T_W;
    // 뉴런 2: index 8~11 (offset 32)
    strength_mem[40] = T_W; strength_mem[41] = T_W;
    strength_mem[42] = T_W; strength_mem[43] = T_W;
    // 뉴런 3: index 12~15 (offset 48)
    strength_mem[60] = T_W; strength_mem[61] = T_W;
    strength_mem[62] = T_W; strength_mem[63] = T_W;
end

// ============================================================
// Weight bit 계산 (combinational)
// ============================================================
wire w_bit [0:3];  // 각 뉴런의 w[j][x_reg]

assign w_bit[0] = (strength_mem[0  * N_INPUT + x_reg] >= T_W) ? 1'b1 : 1'b0;
assign w_bit[1] = (strength_mem[1  * N_INPUT + x_reg] >= T_W) ? 1'b1 : 1'b0;
assign w_bit[2] = (strength_mem[2  * N_INPUT + x_reg] >= T_W) ? 1'b1 : 1'b0;
assign w_bit[3] = (strength_mem[3  * N_INPUT + x_reg] >= T_W) ? 1'b1 : 1'b0;

// ============================================================
// FSM - State Register
// ============================================================
always @(posedge clk or negedge rst_n) begin
    if (!rst_n)
        state <= S_IDLE;
    else
        state <= state_next;
end

// ============================================================
// FSM - Next State Logic
// ============================================================
always @(*) begin
    state_next = state;
    case (state)
        S_IDLE: begin
            if (start)
                state_next = S_INJECT;
        end
        S_INJECT: begin
            if (t_cnt == T_STEPS - 1)
                state_next = S_WTA;
        end
        S_WTA: begin
            state_next = S_STDP;
        end
        S_STDP: begin
            state_next = S_DONE;
        end
        S_DONE: begin
            state_next = S_IDLE;
        end
        default: state_next = S_IDLE;
    endcase
end

// ============================================================
// Time Step Counter
// ============================================================
always @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
        t_cnt <= 4'd0;
    end else begin
        case (state)
            S_IDLE: t_cnt <= 4'd0;
            S_INJECT: t_cnt <= t_cnt + 1'b1;
            default: t_cnt <= 4'd0;
        endcase
    end
end

// ============================================================
// 입력 래치
// ============================================================
always @(posedge clk or negedge rst_n) begin
    if (!rst_n)
        x_reg <= 4'd0;
    else if (state == S_IDLE && start)
        x_reg <= x_in;
end

// ============================================================
// 막전위 업데이트 (LIF)
// v_mem[j] = clip(v_mem[j] + w_bit[j], 0, 15)
// ============================================================
always @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
        v_mem[0] <= 4'd0;
        v_mem[1] <= 4'd0;
        v_mem[2] <= 4'd0;
        v_mem[3] <= 4'd0;
    end else begin
        case (state)
            S_IDLE: begin
                // 패턴 시작 시 리셋
                if (start) begin
                    v_mem[0] <= 4'd0;
                    v_mem[1] <= 4'd0;
                    v_mem[2] <= 4'd0;
                    v_mem[3] <= 4'd0;
                end
            end
            S_INJECT: begin
                // 막전위 += w_bit (saturating)
                v_mem[0] <= (v_mem[0] == 4'd15) ? 4'd15 : v_mem[0] + {3'b0, w_bit[0]};
                v_mem[1] <= (v_mem[1] == 4'd15) ? 4'd15 : v_mem[1] + {3'b0, w_bit[1]};
                v_mem[2] <= (v_mem[2] == 4'd15) ? 4'd15 : v_mem[2] + {3'b0, w_bit[2]};
                v_mem[3] <= (v_mem[3] == 4'd15) ? 4'd15 : v_mem[3] + {3'b0, w_bit[3]};
            end
            default: ;
        endcase
    end
end

// ============================================================
// WTA (Winner-Take-All)
// 동률 시 가장 작은 인덱스 선택
// ============================================================
always @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
        winner_reg <= 2'd0;
        max_v <= 4'd0;
    end else if (state == S_WTA) begin
        // Comparator tree
        if (v_mem[0] >= v_mem[1] && v_mem[0] >= v_mem[2] && v_mem[0] >= v_mem[3]) begin
            winner_reg <= 2'd0;
            max_v <= v_mem[0];
        end else if (v_mem[1] >= v_mem[2] && v_mem[1] >= v_mem[3]) begin
            winner_reg <= 2'd1;
            max_v <= v_mem[1];
        end else if (v_mem[2] >= v_mem[3]) begin
            winner_reg <= 2'd2;
            max_v <= v_mem[2];
        end else begin
            winner_reg <= 2'd3;
            max_v <= v_mem[3];
        end
    end
end

// ============================================================
// STDP Update (LTP only)
// strength[winner][x] = min(strength + 1, 7)
// ============================================================
wire [5:0] stdp_addr;
assign stdp_addr = {winner_reg, 4'b0} + x_reg;  // winner*16 + x

always @(posedge clk) begin
    if (state == S_STDP && train_en) begin
        if (strength_mem[stdp_addr] < STRENGTH_MAX)
            strength_mem[stdp_addr] <= strength_mem[stdp_addr] + DELTA_LTP;
    end
end

// ============================================================
// 출력
// ============================================================
always @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
        winner_out <= 2'd0;
        done <= 1'b0;
    end else begin
        case (state)
            S_WTA: begin
                done <= 1'b0;
            end
            S_DONE: begin
                winner_out <= winner_reg;
                done <= 1'b1;
            end
            default: begin
                done <= 1'b0;
            end
        endcase
    end
end

// ============================================================
// 디버그용 strength 읽기 포트
// ============================================================
// Testbench에서 strength_mem을 직접 접근

endmodule


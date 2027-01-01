// SPDX-FileCopyrightText: 2026 ALENOC
// SPDX-License-Identifier: MIT
//
// Pins and peripherals of the STM32G030C8T6 on TorusCore-A4 revision 1.8, see docs/mcu_pinout_a4.md.
#include "hal.h"
#include "status.h"
#include "stm32g030.h"

enum { A, B, C, D, F = 5 };
enum { MODE_INPUT, MODE_OUTPUT, MODE_FUNCTION, MODE_ANALOG };
enum { PULL_DOWN = 2 };

// Port A
enum { UART_TX = 2, UART_RX = 3, PG_M0 = 4, PG_M1 = 5, PG_M2 = 6, PG_M3 = 7, ENABLE_A = 8, FAN0_PWM = 9,
       BRIDGE_B = 10, SWITCH_RUN = 11, MUX_0 = 12, MUX_1 = 15 };
// Port B
enum { PG_3V3_A = 1, PG_3V3_B = 2, BOOT_M0 = 3, FAN1_PWM = 7, SCL = 8, SDA = 9, PG_SWITCH = 10,
       PG_EFUSE_A = 11, PG_EFUSE_B = 12, SLOT_OK = 13, SENSE0 = 14 };
// Port C, D and F
enum { BRIDGE_A = 6, ENABLE_B = 7, LED_HEARTBEAT = 13, TACH0 = 14, LED_BRIDGE = 15 };
enum { RESET_M0 = 0 };
enum { LED_FAULT = 0, TACH1 = 1 };

#define PWM_STEPS 640u                      // 25 kHz
#define TICK_CYCLES 1600u                   // 0.1 ms
#define TACH_FILTER 8u                      // shorter than 0.8 ms (37500 rpm) is noise
#define I2C_TIMEOUT 100u                    // 10 ms for one transfer
#define LATCH_MARK 0x54520000u
#define RUNNING_MARK 0x52554E21u

static volatile uint32_t ticks, milliseconds;
static volatile struct tach tach[FANS];

// The only interrupt of the firmware, every 0.1 ms. The edges of the fans are collected by the
// hardware and read here, so that noise on these lines cannot stop the main loop.
void SysTick_Handler(void)
{
    static uint8_t part;
    const uint32_t edges = EXTI_FPR1 & (BIT(TACH0) | BIT(TACH1)), now = ++ticks;

    EXTI_FPR1 = edges;
    if (edges & BIT(TACH0) && now - tach[0].last >= TACH_FILTER) {
        tach[0].pulses++;
        tach[0].last = now;
    }
    if (edges & BIT(TACH1) && now - tach[1].last >= TACH_FILTER) {
        tach[1].pulses++;
        tach[1].last = now;
    }
    if (++part == 10) {
        part = 0;
        milliseconds++;
    }
}

uint32_t hal_ms(void)
{
    return milliseconds;
}

void hal_wait(void)
{
    __asm volatile("wfi");
}

void hal_watchdog(void)
{
    IWDG_KR = 0xAAAA;
}

static void pause_us(uint32_t us)
{
    for (us *= 4; us; us--)                 // at least 4 cycles for each turn
        __asm volatile("nop");
}

static void mode(unsigned port, unsigned pin, uint32_t value)
{
    GPIO_MODER(port) = (GPIO_MODER(port) & ~(3u << 2 * pin)) | value << 2 * pin;
}

static void pull(unsigned port, unsigned pin, uint32_t value)
{
    GPIO_PUPDR(port) = (GPIO_PUPDR(port) & ~(3u << 2 * pin)) | value << 2 * pin;
}

static void set(unsigned port, unsigned pin, bool high)
{
    GPIO_BSRR(port) = high ? BIT(pin) : BIT(pin + 16);
}

static bool get(unsigned port, unsigned pin)
{
    return GPIO_IDR(port) >> pin & 1;
}

static void pins(void)
{
    RCC_IOPENR = BIT(A) | BIT(B) | BIT(C) | BIT(D) | BIT(F);
    (void)RCC_IOPENR;

    // Levels and functions first, then directions: both branches off, everything in reset, boot straps released
    GPIO_BSRR(A) = (BIT(ENABLE_A) | BIT(FAN0_PWM) | BIT(SWITCH_RUN) | BIT(MUX_0) | BIT(MUX_1)) << 16;
    GPIO_BSRR(B) = 0xFu << BOOT_M0 | BIT(FAN1_PWM + 16);
    GPIO_BSRR(C) = (BIT(ENABLE_B) | BIT(LED_HEARTBEAT) | BIT(LED_BRIDGE)) << 16;
    GPIO_BSRR(D) = 0xFu << (RESET_M0 + 16);
    GPIO_BSRR(F) = BIT(LED_FAULT + 16);
    GPIO_OTYPER(A) = BIT(SWITCH_RUN);
    GPIO_OTYPER(B) = 0xFu << BOOT_M0 | BIT(SCL) | BIT(SDA);
    GPIO_OTYPER(D) = 0xFu << RESET_M0;
    GPIO_AFRL(A) = 1u << 4 * UART_TX | 1u << 4 * UART_RX;
    GPIO_AFRH(A) = 2u << 4 * (FAN0_PWM - 8);
    GPIO_AFRL(B) = 2u << 4 * FAN1_PWM;
    GPIO_AFRH(B) = 6u << 4 * (SCL - 8) | 6u << 4 * (SDA - 8);

    // Two bits for each pin, pin 15 on the left. PA13 and PA14 stay on the debug port.
    //             15          14          13          12          11          10
    GPIO_MODER(A) = 1u << 30 | 2u << 28 | 2u << 26 | 1u << 24 | 1u << 22 | 0u << 20 |
    //             9: PWM     8           7 to 4: in  3: UART     2: in       1 and 0: analog
                    2u << 18 | 1u << 16 | 0u << 8  | 2u << 6  | 0u << 4  | 15u;
    //             15 to 10   9 and 8     7: PWM      6 to 3      2 and 1     0: analog
    GPIO_MODER(B) = 0u << 20 | 10u << 16 | 2u << 14 | 0x55u << 6 | 0u << 2 | 3u;
    //             15: LED    14: tach    13: LED     12 to 8     7           6: in       5 to 0: not on this package
    GPIO_MODER(C) = 1u << 30 | 0u << 28 | 1u << 26 | 0x3FFu << 16 | 1u << 14 | 0u << 12 | 0xFFFu;
    GPIO_MODER(D) = 0xFFFFFF55u;
    GPIO_MODER(F) = 0xFFFFFFF1u;
    pull(A, UART_RX, PULL_DOWN);            // no current into a module without supply
    pull(A, PG_M2, PULL_DOWN);
    pull(A, PG_M3, PULL_DOWN);
    pull(B, PG_3V3_B, PULL_DOWN);
}

static void watchdog(void)
{
    IWDG_KR = 0xCCCC;                       // cannot be stopped again
    IWDG_KR = 0x5555;
    IWDG_PR = 2;                            // 32 kHz / 16
    IWDG_RLR = 1000;                        // 0.5 s
    while (IWDG_SR)
        ;
    hal_watchdog();
}

static void fans_pwm(void)
{
    TIM1_ARR = TIM17_ARR = PWM_STEPS - 1;
    TIM1_CCR2 = TIM17_CCR1 = 0;             // always low: full speed
    TIM1_CCMR1 = 6u << 12 | BIT(11);        // channel 2, PWM mode 1, with preload
    TIM17_CCMR1 = 6u << 4 | BIT(3);         // channel 1
    TIM1_CCER = BIT(4);                     // output 2
    TIM17_CCER = BIT(2);                    // complementary output 1, same polarity when used alone
    TIM1_BDTR = TIM17_BDTR = BIT(15);
    TIM1_EGR = TIM17_EGR = 1;
    TIM1_CR1 = TIM17_CR1 = BIT(7) | BIT(0);
}

static void adc(void)
{
    ADC_CFGR2 = 1u << 30;                   // 8 MHz
    ADC_CR = BIT(28);                       // regulator
    ADC_CCR = BIT(22);                      // internal reference
    pause_us(20);
    ADC_CR = BIT(28) | BIT(31);             // calibration
    while (ADC_CR & BIT(31))
        ;
    pause_us(1);
    ADC_SMPR = 7;                           // 160.5 cycles
    ADC_ISR = BIT(0);
    ADC_CR = BIT(28) | BIT(0);
    while (!(ADC_ISR & BIT(0)))
        ;
}

static uint16_t convert(unsigned channel)
{
    const uint32_t start = ticks;

    ADC_ISR = BIT(13);
    if (ADC_CHSELR != BIT(channel)) {
        ADC_CHSELR = BIT(channel);
        while (!(ADC_ISR & BIT(13)) && ticks - start < 5)
            ;
    }
    ADC_ISR = BIT(2);
    ADC_CR = BIT(28) | BIT(2);
    while (!(ADC_ISR & BIT(2)))
        if (ticks - start >= 5)
            return 0;                       // the reference reads 0: supply fault
    return (uint16_t)ADC_DR;
}

static void i2c_enable(void)
{
    I2C1_CR1 = 0;
    while (I2C1_CR1 & 1)
        ;
    pause_us(1);
    I2C1_TIMINGR = 3u << 28 | 4u << 20 | 2u << 16 | 0xFu << 8 | 0x13;   // 100 kHz, RM0454 table 113
    I2C1_CR1 = 1;
}

static void console(void)
{
    USART2_BRR = (CLOCK_HZ + 57600) / 115200;
    USART2_CR3 = BIT(6);                    // receive by DMA
    DMAMUX1_C0CR = 52;                      // USART2_RX
    DMA1_CPAR1 = USART2_RDR_ADDRESS;
    DMA1_CMAR1 = (uint32_t)(uintptr_t)torus_console;
    DMA1_CNDTR1 = CONSOLE_SIZE;
    DMA1_CCR1 = BIT(7) | BIT(5) | BIT(0);   // bytes, circular
    USART2_CR1 = BIT(3) | BIT(2) | BIT(0);
}

void hal_init(void)
{
    pins();
    watchdog();
    RCC_AHBENR |= BIT(0);                                           // DMA1
    RCC_APBENR1 |= BIT(28) | BIT(27) | BIT(21) | BIT(17) | BIT(10); // PWR, DBG, I2C1, USART2, backup registers
    RCC_APBENR2 |= BIT(20) | BIT(18) | BIT(11) | BIT(0);            // ADC, TIM17, TIM1, SYSCFG
    (void)RCC_APBENR2;
    PWR_CR1 |= BIT(8);                                              // backup registers can be written
    fans_pwm();
    adc();
    i2c_enable();
    console();
    EXTI_EXTICR1 = 5u << 8;                                         // line 1: port F
    EXTI_EXTICR4 = 2u << 16;                                        // line 14: port C
    EXTI_FTSR1 = EXTI_IMR1 = BIT(TACH0) | BIT(TACH1);               // the flags need the mask, the NVIC stays off
    SYSTICK_RVR = TICK_CYCLES - 1;
    SYSTICK_CVR = 0;
    SYSTICK_CSR = 7;
}

void hal_read(struct inputs *in)
{
    static const uint8_t channel[ADC_INPUTS] = {0, 1, 8, 13};
    const uint32_t a = GPIO_IDR(A), b = GPIO_IDR(B);                // both sense pins in one read

    in->slot_ok = b >> SLOT_OK & 1;
    in->switch_ok = b >> PG_SWITCH & 1;
    in->rails_a = (uint8_t)((b >> PG_EFUSE_A & 1 ? RAIL_EFUSE : 0) | (b >> PG_3V3_A & 1 ? RAIL_3V3 : 0) |
                            (a >> PG_M0 & 1 ? RAIL_5V_FIRST : 0) | (a >> PG_M1 & 1 ? RAIL_5V_SECOND : 0));
    in->rails_b = (uint8_t)((b >> PG_EFUSE_B & 1 ? RAIL_EFUSE : 0) | (b >> PG_3V3_B & 1 ? RAIL_3V3 : 0) |
                            (a >> PG_M2 & 1 ? RAIL_5V_FIRST : 0) | (a >> PG_M3 & 1 ? RAIL_5V_SECOND : 0));
    in->sense = b >> SENSE0 & 3;
    in->bridge_a = !get(C, BRIDGE_A);
    in->bridge_b = !(a >> BRIDGE_B & 1);
    for (unsigned n = 0; n < ADC_INPUTS; n++)
        in->adc[n] = convert(channel[n]);
    in->reference_cal = VREFINT_CAL;
    for (unsigned n = 0; n < FANS; n++) {
        __asm volatile("cpsid i");
        in->tach[n].pulses = tach[n].pulses;
        in->tach[n].last = tach[n].last;
        __asm volatile("cpsie i");
    }
}

void hal_write(const struct outputs *out)
{
    const uint32_t low = PWM_STEPS - PWM_STEPS * out->duty / 100;   // the stage on the board inverts

    // Debuggers make the watchdog stop together with the program. Not while the modules have power:
    // then a stopped program must end in a reset, and the reset switches both branches off.
    if (out->enable_a)
        DBG_APB_FZ1 &= ~BIT(12);

    // Switching off comes first, branch B before A
    if (!out->enable_b)
        set(C, ENABLE_B, false);
    for (unsigned n = 0; n < MODULES; n++) {
        set(B, BOOT_M0 + n, !out->boot_low[n]);
        set(D, RESET_M0 + n, out->release[n]);
    }
    set(A, ENABLE_A, out->enable_a);
    if (out->enable_b)
        set(C, ENABLE_B, true);
    set(A, SWITCH_RUN, out->switch_run);

    if (!out->uart_tx)
        mode(A, UART_TX, MODE_INPUT);       // before the switch of the lines
    set(A, MUX_0, out->mux & 1);
    set(A, MUX_1, out->mux & 2);
    if (out->uart_tx)
        mode(A, UART_TX, MODE_FUNCTION);

    pull(A, PG_M2, out->no_pcb_b ? PULL_DOWN : 0);
    pull(A, PG_M3, out->no_pcb_b ? PULL_DOWN : 0);
    pull(B, PG_3V3_B, out->no_pcb_b ? PULL_DOWN : 0);

    TIM1_CCR2 = TIM17_CCR1 = low;
    set(C, LED_HEARTBEAT, out->led_heartbeat);
    set(C, LED_BRIDGE, out->led_bridge);
    set(F, LED_FAULT, out->led_fault);
}

// ---------------------------------------------------------------- I2C1

enum { TXIS = 1 << 1, RXNE = 1 << 2, NACKF = 1 << 4, STOPF = 1 << 5, TC = 1 << 6, BERR = 1 << 8, ARLO = 1 << 9 };
#define CLEAR_ALL 0x3F38u

static bool wait_flag(uint32_t flag, uint32_t start)
{
    for (;;) {
        const uint32_t isr = I2C1_ISR;
        if (isr & BERR)                     // can be false, the transfer goes on (ES0486, 2.8.2)
            I2C1_ICR = BERR;
        if (isr & (NACKF | ARLO))
            return false;
        if (isr & flag)
            return true;
        if (ticks - start >= I2C_TIMEOUT)
            return false;
    }
}

static bool transfer(uint8_t address, const uint8_t *tx, uint8_t tx_length, uint8_t *rx, uint8_t rx_length, uint32_t start)
{
    if (tx_length) {
        I2C1_CR2 = (uint32_t)address << 1 | (uint32_t)tx_length << 16 | BIT(13) | (rx_length ? 0 : BIT(25));
        while (tx_length--) {
            if (!wait_flag(TXIS, start))
                return false;
            I2C1_TXDR = *tx++;
        }
        if (rx_length && !wait_flag(TC, start))
            return false;
    }
    if (rx_length) {
        I2C1_CR2 = (uint32_t)address << 1 | BIT(10) | (uint32_t)rx_length << 16 | BIT(13) | BIT(25);
        while (rx_length--) {
            if (!wait_flag(RXNE, start))
                return false;
            *rx++ = (uint8_t)I2C1_RXDR;
        }
    }
    return wait_flag(STOPF, start);
}

enum i2c_result hal_i2c(uint8_t address, const uint8_t *tx, uint8_t tx_length, uint8_t *rx, uint8_t rx_length)
{
    const uint32_t start = ticks;
    enum i2c_result result = I2C_OK;

    I2C1_ICR = CLEAR_ALL;
    if (!transfer(address, tx, tx_length, rx, rx_length, start)) {
        result = I2C_FAILED;
        if (I2C1_ISR & NACKF) {             // the hardware sends the stop by itself
            while (!(I2C1_ISR & STOPF) && ticks - start < I2C_TIMEOUT)
                ;
            if (I2C1_ISR & STOPF)
                result = I2C_NO_ANSWER;
        }
        i2c_enable();                       // clean state for the next transfer
    }
    I2C1_ICR = CLEAR_ALL;
    return result;
}

bool hal_i2c_free(void)
{
    return (GPIO_IDR(B) >> SCL & 3) == 3;
}

void hal_i2c_clear(void)
{
    I2C1_CR1 = 0;
    GPIO_BSRR(B) = BIT(SCL) | BIT(SDA);
    mode(B, SCL, MODE_OUTPUT);
    mode(B, SDA, MODE_OUTPUT);
    for (unsigned n = 0; n < 9 && !get(B, SDA); n++) {
        set(B, SCL, false);
        pause_us(5);
        set(B, SCL, true);
        pause_us(5);
    }
    set(B, SCL, false);                     // stop: SDA rises while SCL is high
    pause_us(5);
    set(B, SDA, false);
    pause_us(5);
    set(B, SCL, true);
    pause_us(5);
    set(B, SDA, true);
    pause_us(5);
    mode(B, SCL, MODE_FUNCTION);
    mode(B, SDA, MODE_FUNCTION);
    i2c_enable();
}

// ---------------------------------------------------------------- memory for the fault

uint8_t hal_latch_read(struct latch *latch)
{
    const uint8_t flags = (uint8_t)(RCC_CSR >> 24);

    RCC_CSR |= BIT(23);                     // clear the flags
    if (flags & 0x08) {                     // power cycle: a person did it
        RCC_BDCR = BIT(16);                 // these registers can hold random values, and some of them
        (void)RCC_BDCR;                     // can take pins away from the ports (ES0486, 2.2.10)
        RCC_BDCR = 0;
        *latch = (struct latch){0};
        return 0;
    }
    const uint32_t value = TAMP_BKP0R;
    *latch = (struct latch){0};
    if ((value & 0xFFFF0000u) == LATCH_MARK) {
        latch->fault = (uint8_t)(value >> 8);
        latch->detail = (uint8_t)value;
    }
    latch->running = TAMP_BKP1R == RUNNING_MARK;
    return flags;
}

void hal_latch_write(struct latch latch)
{
    TAMP_BKP0R = latch.fault ? LATCH_MARK | (uint32_t)latch.fault << 8 | latch.detail : 0;
    TAMP_BKP1R = latch.running ? RUNNING_MARK : 0;
}

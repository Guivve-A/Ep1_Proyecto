/*
 * disparo_ep1.ino - Sistema de disparo para el rectificador monofasico totalmente controlado
 *                   del equipo Mawdsley's (Electronica de Potencia I, ESPOL).
 *
 * Placa: Arduino Nano (ATmega328P, 16 MHz) sobre la tarjeta de disparo EP1.
 *
 *  - Cruce por cero: comparador LM393 con histeresis -> D8 (ICP1). El Timer1 (0,5 us por tick)
 *    captura cada flanco sin depender de la latencia de interrupciones.
 *  - Disparo: comparacion OCR1A (inicio del pulso) y OCR1B (fin del pulso, 200 us).
 *  - Salidas: D3..D6 -> ULN2003 -> optoacopladores PC817 -> P1..P4 (colector abierto a COMMON),
 *    hacia las entradas G del Mawdsley's (activas en bajo, pull-up interno a +15 V).
 *  - Pares: semiciclo positivo P1 + P4, semiciclo negativo P2 + P3. JP_POL invierte los pares.
 *  - Seguridad: interruptor ARMADO fisico, arranque suave, enganche de 10 ciclos, perdida de
 *    sincronismo en 30 ms, perro guardian en modo interrupcion, modo PRUEBA bloqueado si hay red.
 *
 * ADVERTENCIA: la tarjeta controla un convertidor conectado a la red (120 V / 270 V). Es un
 * prototipo educativo, no un equipo certificado. Leer el manual antes de conectar.
 *
 * Compilar: Arduino IDE, placa "Arduino Nano", procesador ATmega328P (o "Old Bootloader" en clones).
 * Libreria: SSD1306Ascii (Bill Greiman), desde el Gestor de Librerias. La pantalla es opcional.
 */
#include <avr/io.h>
#include <avr/interrupt.h>
#include <avr/wdt.h>
#include <util/atomic.h>
#include <Wire.h>
#include "SSD1306Ascii.h"
#include "SSD1306AsciiWire.h"
#include "disparo_core.h"

// ------------------------------------------------------------------ pines (ver esquematico)
const uint8_t PIN_ZC_INT   = 2;    // copia del cruce por cero (no se usa: la captura va por D8)
const uint8_t PIN_ARMADO   = 7;    // lee el riel +5V_PULSOS (interruptor ARMADO)
const uint8_t PIN_ZC       = 8;    // ICP1
const uint8_t PIN_LED_SYNC = 9;
const uint8_t PIN_LED_FALLA = 10;
const uint8_t PIN_JP_POL   = 11;   // a GND = invertir pares
const uint8_t PIN_JP_TEST  = 12;   // a GND al encender = modo prueba sin red
const uint8_t PIN_LED_VIDA = 13;
const uint8_t PIN_POT      = A0;   // angulo de disparo
const uint8_t PIN_DELTA    = A1;   // calibracion de fase (trimmer)
const uint8_t PIN_VBUS     = A2;   // bus DC / 5,7

// Salidas P1..P4 en el puerto D
#define BIT_P1  _BV(PD3)
#define BIT_P2  _BV(PD4)
#define BIT_P3  _BV(PD5)
#define BIT_P4  _BV(PD6)
#define MASCARA_P  (BIT_P1 | BIT_P2 | BIT_P3 | BIT_P4)
#define PAR_A      (BIT_P1 | BIT_P4)
#define PAR_B      (BIT_P2 | BIT_P3)

// ------------------------------------------------------------------ parametros
const uint16_t ANCHO_PULSO = 400;         // ticks = 200 us (el Mawdsley's lo ensancha a 2,5 ms)
const uint32_t TIMEOUT_SYNC_MS = 30;
const int32_t  PASO_RAMPA_CD = 60;        // 0,6 grados cada 10 ms = 60 grados/s al subir la tension
const float    V_PUENTE = 267.0;          // tension del puente medida en la Practica 2 (V eficaces)
const float    K_VBUS = 5.0 * 5.7 / 1023.0;
const float    VBUS_MIN = 9.0, VBUS_MAX = 27.0;

// ------------------------------------------------------------------ estado compartido con ISR
volatile dc_estado_t g_s;
volatile uint8_t  g_par_pendiente = 0;
volatile uint8_t  g_habilitado = 0;        // el lazo principal permite disparar
volatile uint32_t g_ultimo_flanco_ms = 0;
volatile uint16_t g_capturas = 0;
volatile uint8_t  g_falla_wdt = 0;
volatile uint16_t g_disparos = 0;
uint8_t modo_prueba = 0;

SSD1306AsciiWire oled;
uint8_t hay_oled = 0;

enum Estado { SIN_RED, ENGANCHANDO, LISTO, DISPARANDO, FALLA };
const char *const NOMBRE_ESTADO[] = {"SIN RED", "ENGANCHANDO", "LISTO (SEGURO)", "DISPARANDO", "FALLA"};

// ------------------------------------------------------------------ interrupciones
static inline void programar_disparo(dc_orden_t o)
{
    if (o.par == DC_PAR_NINGUNO || !g_habilitado) return;
    g_par_pendiente = (o.par == DC_PAR_A) ? PAR_A : PAR_B;
    OCR1A = o.t_disparo;
    TIFR1 = _BV(OCF1A);                 // descarta una coincidencia vieja
    TIMSK1 |= _BV(OCIE1A);
}

static inline void atender_flanco(uint8_t subida, uint16_t t)
{
    dc_orden_t o = dc_flanco((dc_estado_t *)&g_s, subida, t);
    g_ultimo_flanco_ms = millis();
    programar_disparo(o);
}

ISR(TIMER1_CAPT_vect)
{
    uint16_t t = ICR1;
    uint8_t subida = (TCCR1B & _BV(ICES1)) ? 1 : 0;
    TCCR1B ^= _BV(ICES1);               // siguiente flanco: el contrario
    TIFR1 = _BV(ICF1);                   // obligatorio tras cambiar ICES1
    // el nivel real del pin confirma el tipo de flanco (un flanco perdido no desincroniza)
    uint8_t nivel = (PINB & _BV(PB0)) ? 1 : 0;
    if (nivel != subida) {
        if (nivel) TCCR1B &= ~_BV(ICES1); else TCCR1B |= _BV(ICES1);
        TIFR1 = _BV(ICF1);
        return;
    }
    g_capturas++;
    if (modo_prueba) return;             // en prueba solo se cuentan: si hay red, es falla
    atender_flanco(subida, t);
}

ISR(TIMER1_COMPA_vect)
{
    TIMSK1 &= ~_BV(OCIE1A);
    if (!g_habilitado || !g_s.enganchado) return;
    PORTD = (PORTD & ~MASCARA_P) | g_par_pendiente;     // inicio del pulso del par
    OCR1B = OCR1A + ANCHO_PULSO;
    TIFR1 = _BV(OCF1B);
    TIMSK1 |= _BV(OCIE1B);
    g_disparos++;
}

ISR(TIMER1_COMPB_vect)
{
    PORTD &= ~MASCARA_P;                 // fin del pulso
    TIMSK1 &= ~_BV(OCIE1B);
}

// Modo prueba: el Timer2 genera flancos sinteticos a 60,1 Hz (sin red conectada)
ISR(TIMER2_COMPA_vect)
{
    static uint8_t subida = 1;
    atender_flanco(subida, TCNT1);
    subida ^= 1;
}

// Perro guardian en modo interrupcion: si el lazo se cuelga, se apagan los pulsos (sin reinicio,
// asi no hay bucle de reinicios con el bootloader viejo de los Nano clonados).
ISR(WDT_vect)
{
    g_falla_wdt = 1;
    g_habilitado = 0;
    PORTD &= ~MASCARA_P;
    TIMSK1 &= ~(_BV(OCIE1A) | _BV(OCIE1B));
}

// ------------------------------------------------------------------ configuracion
static void configurar_timer1()
{
    TCCR1A = 0;                                   // modo normal (el core de Arduino lo deja en PWM)
    TCCR1B = _BV(ICNC1) | _BV(CS11);              // cancelador de ruido, prescaler 8 -> 0,5 us
    if (!(PINB & _BV(PB0))) TCCR1B |= _BV(ICES1); // si la entrada esta baja, el proximo flanco es de subida
    TIFR1 = _BV(ICF1) | _BV(OCF1A) | _BV(OCF1B);
    TIMSK1 = _BV(ICIE1);
}

static void configurar_timer2_prueba()
{
    TCCR2A = _BV(WGM21);                          // CTC
    TCCR2B = _BV(CS22) | _BV(CS21) | _BV(CS20);   // 16 MHz / 1024 = 15625 Hz
    OCR2A = 129;                                  // 15625 / 130 = 120,2 Hz -> 60,1 Hz de red simulada
    TIMSK2 = _BV(OCIE2A);
}

static void perro_guardian()
{
    cli();
    wdt_reset();
    WDTCSR = _BV(WDCE) | _BV(WDE);
    WDTCSR = _BV(WDIE) | _BV(WDP2) | _BV(WDP0);   // interrupcion cada 0,5 s sin reinicio
    sei();
}

static uint16_t leer_adc(uint8_t pin)
{
    uint32_t acc = 0;
    for (uint8_t i = 0; i < 8; i++) acc += analogRead(pin);
    return (uint16_t)(acc >> 3);
}

void setup()
{
    PORTD &= ~MASCARA_P;
    DDRD |= MASCARA_P;
    pinMode(PIN_ZC, INPUT);
    pinMode(PIN_ZC_INT, INPUT);
    pinMode(PIN_ARMADO, INPUT);
    pinMode(PIN_JP_POL, INPUT_PULLUP);
    pinMode(PIN_JP_TEST, INPUT_PULLUP);
    pinMode(PIN_LED_SYNC, OUTPUT);
    pinMode(PIN_LED_FALLA, OUTPUT);
    pinMode(PIN_LED_VIDA, OUTPUT);
    Serial.begin(115200);

    dc_iniciar((dc_estado_t *)&g_s);
    delay(20);
    modo_prueba = (digitalRead(PIN_JP_TEST) == LOW);
    g_s.invertir = (digitalRead(PIN_JP_POL) == LOW);

    Wire.begin();
    Wire.setClock(400000);
    Wire.setWireTimeout(3000, true);              // un bus I2C colgado no bloquea el lazo
    Wire.beginTransmission(0x3C);
    hay_oled = (Wire.endTransmission() == 0);
    if (hay_oled) {
        oled.begin(&Adafruit128x64, 0x3C);
        oled.setFont(System5x7);
        oled.clear();
    }

    configurar_timer1();
    if (modo_prueba) configurar_timer2_prueba();
    perro_guardian();

    Serial.println(F("# EP1 disparo - Mawdsley's. Pares: + -> P1+P4, - -> P2+P3"));
    Serial.println(modo_prueba ? F("# MODO PRUEBA: red simulada a 60,1 Hz. NO conectar al Mawdsley's.")
                               : F("# Modo normal: sincronizado con la red por el LM393."));
    if (g_s.invertir) Serial.println(F("# JP_POL colocado: pares invertidos"));
}

// ------------------------------------------------------------------ lazo principal (cada 10 ms)
static int32_t alfa_actual = DC_ALFA_MAX_CD;
static uint8_t armado_prev = 0, enganche_prev = 0;
static uint32_t t_ctrl = 0, t_pantalla = 0, t_serial = 0;

static Estado calcular_estado(uint8_t armado, uint8_t enganchado, uint8_t sin_red, uint8_t falla)
{
    if (falla) return FALLA;
    if (sin_red) return SIN_RED;
    if (!enganchado) return ENGANCHANDO;
    return armado ? DISPARANDO : LISTO;
}

void loop()
{
    wdt_reset();
    uint32_t ahora = millis();
    if (ahora - t_ctrl < 10) return;
    t_ctrl = ahora;

    // entradas
    uint8_t armado = (digitalRead(PIN_ARMADO) == HIGH);
    int32_t alfa_obj = dc_pot_a_alfa(leer_adc(PIN_POT));
    int32_t delta = dc_pot_a_delta(leer_adc(PIN_DELTA));
    float vbus = leer_adc(PIN_VBUS) * K_VBUS;

    uint32_t ult;
    uint16_t capturas, periodo, rech, fr;
    uint8_t enganchado;
    ATOMIC_BLOCK(ATOMIC_RESTORESTATE) {
        ult = g_ultimo_flanco_ms;
        capturas = g_capturas;
        periodo = g_s.periodo;
        enganchado = g_s.enganchado;
        rech = g_s.rechazados;
        fr = g_s.fuera_rango;
    }
    uint8_t sin_red = (ahora - ult > TIMEOUT_SYNC_MS);
    if (sin_red && !modo_prueba) {
        ATOMIC_BLOCK(ATOMIC_RESTORESTATE) { dc_perder_sincronismo((dc_estado_t *)&g_s); }
        enganchado = 0;
    }

    // fallas: red presente en modo prueba, bus fuera de rango, perro guardian
    uint8_t falla_red_en_prueba = modo_prueba && capturas > 5;
    uint8_t falla_bus = (vbus < VBUS_MIN || vbus > VBUS_MAX);
    uint8_t falla = falla_red_en_prueba || falla_bus || g_falla_wdt;

    // arranque suave: al armar o al (re)enganchar se parte de alfa maximo
    if ((armado && !armado_prev) || (enganchado && !enganche_prev)) alfa_actual = DC_ALFA_MAX_CD;
    armado_prev = armado;
    enganche_prev = enganchado;
    alfa_actual = dc_rampa(alfa_actual, alfa_obj, PASO_RAMPA_CD);

    uint16_t frac = dc_frac_q16(alfa_actual, delta, ANCHO_PULSO, periodo);
    uint8_t permitir = armado && enganchado && !falla;
    ATOMIC_BLOCK(ATOMIC_RESTORESTATE) {
        g_s.frac_q16 = frac;
        g_habilitado = permitir;
        if (!permitir) {
            PORTD &= ~MASCARA_P;
            TIMSK1 &= ~(_BV(OCIE1A) | _BV(OCIE1B));
        }
    }

    Estado e = calcular_estado(armado, enganchado, sin_red && !modo_prueba, falla);

    // indicadores
    digitalWrite(PIN_LED_SYNC, enganchado ? HIGH : ((ahora / 250) & 1 && !sin_red));
    digitalWrite(PIN_LED_FALLA, falla ? HIGH : (armado && !enganchado ? ((ahora / 125) & 1) : LOW));
    digitalWrite(PIN_LED_VIDA, (ahora / 500) & 1);

    float alfa_ef = frac * 180.0 / 65536.0;
    float vdc_r = 0.45 * V_PUENTE * (1.0 + cos(alfa_ef * PI / 180.0));
    uint16_t fx100 = dc_frecuencia_x100(periodo);

    if (hay_oled && ahora - t_pantalla >= 250) {
        t_pantalla = ahora;
        oled.setCursor(0, 0);
        oled.print(modo_prueba ? F("EP1 * MODO PRUEBA *") : F("EP1 DISPARO SCR"));
        oled.clearToEOL();
        oled.setCursor(0, 1);
        oled.print(armado ? F("ARMADO") : F("SEGURO (desarmado)"));
        oled.clearToEOL();
        oled.set2X();
        oled.setCursor(0, 2);
        oled.print(F("a="));
        oled.print(alfa_actual / 100.0, 1);
        oled.clearToEOL();
        oled.set1X();
        oled.setCursor(0, 4);
        oled.print(F("d="));
        oled.print(delta / 100.0, 1);
        oled.print(F(" f="));
        if (enganchado) oled.print(fx100 / 100.0, 2); else oled.print(F("--.--"));
        oled.clearToEOL();
        oled.setCursor(0, 5);
        oled.print(F("Vdc(R)~"));
        oled.print(vdc_r, 0);
        oled.print(F("V bus="));
        oled.print(vbus, 1);
        oled.clearToEOL();
        oled.setCursor(0, 7);
        oled.print(falla_red_en_prueba ? "RED EN PRUEBA!" : (g_falla_wdt ? "FALLA WDT" : (falla_bus ? "FALLA BUS DC" : NOMBRE_ESTADO[e])));
        oled.clearToEOL();
    }

    if (ahora - t_serial >= 250) {
        t_serial = ahora;
        Serial.print(F("alfa="));    Serial.print(alfa_actual / 100.0, 2);
        Serial.print(F(" obj="));    Serial.print(alfa_obj / 100.0, 2);
        Serial.print(F(" delta="));  Serial.print(delta / 100.0, 2);
        Serial.print(F(" f="));      Serial.print(fx100 / 100.0, 2);
        Serial.print(F(" vbus="));   Serial.print(vbus, 1);
        Serial.print(F(" rech="));   Serial.print(rech);
        Serial.print(F(" fuera="));  Serial.print(fr);
        Serial.print(F(" estado=")); Serial.println(NOMBRE_ESTADO[e]);
    }
}

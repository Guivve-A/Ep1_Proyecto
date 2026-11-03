// Pruebas en PC de la logica de disparo (disparo_core). Compilar y correr:
//   g++ -std=c++11 -Wall -Wextra -I../disparo_ep1 test_core.cpp ../disparo_ep1/disparo_core.cpp -o test_core && ./test_core
// Debe terminar con "TODAS LAS PRUEBAS PASARON". No se carga nada al Arduino antes de eso.
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <initializer_list>
#include "disparo_core.h"

static int fallas = 0, total = 0;
#define CHECK(c, ...) do { total++; if (!(c)) { fallas++; printf("  FALLA %s:%d: ", __FILE__, __LINE__); printf(__VA_ARGS__); printf("\n"); } } while (0)

struct Orden { double t_ms; int par; };

// Simula una red de frecuencia f durante n periodos. Tiempo en ticks de 0,5 us (32 bits) que se
// pasa al nucleo truncado a 16 bits, como hace el ICR1 del AVR.
static int simular(dc_estado_t *s, double f, int n, double t0_ms, Orden *out, int maxo,
                   double ruido_ms = -1, int perder_bajada = -1)
{
    int k = 0;
    double T = 1000.0 / f;
    for (int i = 0; i < n; i++) {
        double ts = t0_ms + i * T, tb = ts + T / 2;
        uint32_t ts_t = (uint32_t)llround(ts * 2000.0), tb_t = (uint32_t)llround(tb * 2000.0);
        dc_orden_t o = dc_flanco(s, 1, (uint16_t)ts_t);
        if (o.par && k < maxo) { out[k].t_ms = ts + (uint16_t)(o.t_disparo - (uint16_t)ts_t) / 2000.0; out[k].par = o.par; k++; }
        if (ruido_ms > 0 && i == n / 2) {            // pulso de ruido 1 ms despues del flanco real
            dc_flanco(s, 0, (uint16_t)(ts_t + (uint32_t)(ruido_ms * 2000)));
            dc_flanco(s, 1, (uint16_t)(ts_t + (uint32_t)(ruido_ms * 2000) + 100));
        }
        if (i == perder_bajada) continue;
        o = dc_flanco(s, 0, (uint16_t)tb_t);
        if (o.par && k < maxo) { out[k].t_ms = tb + (uint16_t)(o.t_disparo - (uint16_t)tb_t) / 2000.0; out[k].par = o.par; k++; }
    }
    return k;
}

static dc_estado_t nuevo(double alfa_deg, int invertir = 0)
{
    dc_estado_t s;
    dc_iniciar(&s);
    s.invertir = (uint8_t)invertir;
    s.frac_q16 = dc_frac_q16((int32_t)llround(alfa_deg * 100), 0, 400, 33333);
    return s;
}

int main()
{
    Orden o[400];
    printf("1) Enganche y precision a 60 Hz\n");
    for (double alfa : {5.0, 30.0, 90.0, 150.0, 170.0}) {
        dc_estado_t s = nuevo(alfa);
        int n = simular(&s, 60.0, 40, 3.0, o, 400);
        CHECK(s.enganchado, "no engancho con alfa %.0f", alfa);
        // no dispara antes de enganchar: 10 periodos validos -> el primer disparo es en el semiciclo 21
        CHECK(n >= 2 * (40 - 11) - 1 && n <= 2 * (40 - 10), "n = %d ordenes", n);
        double peor = 0;
        for (int i = 0; i < n; i++) {
            double T = 1000.0 / 60.0;
            double fase = fmod(o[i].t_ms - 3.0, T / 2);               // tiempo desde el cruce
            double err = fabs(fase - alfa / 180.0 * T / 2) * 360.0 / T;   // en grados
            if (err > peor) peor = err;
        }
        CHECK(peor < 0.05, "error de alfa %.4f grados (alfa %.0f)", peor, alfa);
        printf("   alfa %5.1f: %3d ordenes, error maximo %.4f grados\n", alfa, n, peor);
    }

    printf("2) Par correcto en cada semiciclo y polaridad invertida\n");
    {
        dc_estado_t s = nuevo(60);
        int n = simular(&s, 60.0, 30, 0.0, o, 400);
        int bien = 0;
        for (int i = 0; i < n; i++) {
            double T = 1000.0 / 60.0;
            int positivo = fmod(o[i].t_ms, T) < T / 2;
            if ((positivo && o[i].par == DC_PAR_A) || (!positivo && o[i].par == DC_PAR_B)) bien++;
        }
        CHECK(bien == n && n > 0, "%d de %d en el par correcto", bien, n);
        dc_estado_t si = nuevo(60, 1);
        int ni = simular(&si, 60.0, 30, 0.0, o, 400);
        int inv = 0;
        for (int i = 0; i < ni; i++) {
            double T = 1000.0 / 60.0;
            int positivo = fmod(o[i].t_ms, T) < T / 2;
            if ((positivo && o[i].par == DC_PAR_B) || (!positivo && o[i].par == DC_PAR_A)) inv++;
        }
        CHECK(inv == ni && ni > 0, "JP_POL: %d de %d invertidos", inv, ni);
        printf("   normal %d/%d, invertido %d/%d\n", bien, n, inv, ni);
    }

    printf("3) Desborde del contador de 16 bits (32,768 ms)\n");
    {
        dc_estado_t s = nuevo(45);
        int n = simular(&s, 60.0, 200, 32.0, o, 400);      // cruza el desborde muchas veces
        double peor = 0;
        for (int i = 0; i < n; i++) {
            double T = 1000.0 / 60.0;
            double fase = fmod(o[i].t_ms - 32.0, T / 2);
            double err = fabs(fase - 45.0 / 180.0 * T / 2) * 360.0 / T;
            if (err > peor) peor = err;
        }
        CHECK(s.enganchado && peor < 0.05, "error %.4f grados tras %d ordenes", peor, n);
        printf("   %d ordenes, error maximo %.4f grados\n", n, peor);
    }

    printf("4) Rango de frecuencia 54-66 Hz\n");
    for (double f : {55.0, 59.5, 60.5, 65.0}) {
        dc_estado_t s = nuevo(90);
        simular(&s, f, 40, 1.0, o, 400);
        CHECK(s.enganchado, "no engancho a %.1f Hz", f);
        uint16_t fx = dc_frecuencia_x100(s.periodo);
        CHECK(fabs(fx / 100.0 - f) < 0.05, "frecuencia medida %.2f Hz, real %.1f", fx / 100.0, f);
    }
    for (double f : {50.0, 70.0}) {
        dc_estado_t s = nuevo(90);
        int n = simular(&s, f, 40, 1.0, o, 400);
        CHECK(!s.enganchado && n == 0, "engancho o disparo a %.0f Hz (n = %d)", f, n);
    }

    printf("5) Ruido: pulso espurio de 1 ms en medio de la simulacion\n");
    {
        dc_estado_t s = nuevo(90);
        int n = simular(&s, 60.0, 40, 0.0, o, 400, 1.0);
        CHECK(s.rechazados == 2, "rechazados = %u (esperado 2)", s.rechazados);
        CHECK(s.enganchado, "perdio el enganche por el ruido");
        int dobles = 0;
        for (int i = 1; i < n; i++) if (o[i].t_ms - o[i - 1].t_ms < 5.0) dobles++;
        CHECK(dobles == 0, "%d disparos dobles", dobles);
        printf("   rechazados %u, enganchado %d, disparos dobles %d\n", s.rechazados, s.enganchado, dobles);
    }

    printf("6) Flanco perdido: se desengancha y vuelve a enganchar sin disparos erroneos\n");
    {
        dc_estado_t s = nuevo(90);
        int n = simular(&s, 60.0, 60, 0.0, o, 400, -1, 25);
        int malos = 0;
        for (int i = 0; i < n; i++) {
            double T = 1000.0 / 60.0;
            int positivo = fmod(o[i].t_ms, T) < T / 2;
            if (!((positivo && o[i].par == DC_PAR_A) || (!positivo && o[i].par == DC_PAR_B))) malos++;
        }
        CHECK(malos == 0, "%d disparos en el semiciclo equivocado", malos);
        CHECK(s.enganchado, "no volvio a enganchar");
        printf("   ordenes %d, en semiciclo equivocado %d, enganchado %d\n", n, malos, s.enganchado);
    }

    printf("7) Perdida de sincronismo detenida por el lazo principal\n");
    {
        dc_estado_t s = nuevo(90);
        simular(&s, 60.0, 30, 0.0, o, 400);
        dc_perder_sincronismo(&s);
        dc_orden_t r = dc_flanco(&s, 1, 1234);
        CHECK(!s.enganchado && r.par == DC_PAR_NINGUNO, "sigue disparando tras perder el sincronismo");
    }

    printf("8) Limites de alfa, calibracion y pulso antes del siguiente cruce\n");
    {
        uint16_t f1 = dc_frac_q16(17000, 3000, 400, 33333);        // 200 grados pedidos
        double a1 = f1 * 180.0 / 65536.0;
        double pw = 400 * 360.0 / 33333;
        CHECK(a1 + pw <= 175.01, "alfa efectivo %.2f + pulso %.2f > 175", a1, pw);
        uint16_t f2 = dc_frac_q16(200, -3000, 400, 33333);          // -28 grados pedidos
        CHECK(fabs(f2 * 180.0 / 65536.0 - 5.0) < 0.01, "minimo %.3f grados", f2 * 180.0 / 65536.0);
        CHECK(dc_pot_a_alfa(0) == 17000 && dc_pot_a_alfa(1023) == 500, "potenciometro %ld / %ld",
              (long)dc_pot_a_alfa(0), (long)dc_pot_a_alfa(1023));
        CHECK(dc_pot_a_delta(512) == 0 && dc_pot_a_delta(0) == -3000 && dc_pot_a_delta(1023) == 3000,
              "trimmer %ld / %ld / %ld", (long)dc_pot_a_delta(0), (long)dc_pot_a_delta(512), (long)dc_pot_a_delta(1023));
        printf("   alfa max efectivo %.2f + %.2f grados, minimo %.2f grados\n", a1, pw, f2 * 180.0 / 65536.0);
    }

    printf("9) Arranque suave\n");
    {
        int32_t a = 17000;
        int pasos = 0;
        while (a > 1800 && pasos < 1000) { a = dc_rampa(a, 1800, 300); pasos++; }
        CHECK(a == 1800 && pasos == 51, "llego a %ld en %d pasos", (long)a, pasos);
        CHECK(dc_rampa(1800, 9000, 300) == 9000, "subir alfa debe ser inmediato");
    }

    printf("\n%d verificaciones, %d fallas\n", total, fallas);
    if (fallas == 0) printf("TODAS LAS PRUEBAS PASARON\n");
    return fallas ? 1 : 0;
}

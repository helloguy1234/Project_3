/* C1_nested_switch: Nested 2-level FSM switch dispatch reaching 3 code targets.
 * Outer switch: state (0, 1, 2)
 * Inner switch: event (0, 1)
 */
typedef void (*handler_t)(void);

void target_0(void);
void target_1(void);
void target_2(void);

void dispatch_fsm(int state, int event) {
    handler_t target;
    switch (state) {
        case 0:
            switch (event) {
                case 0:
                    target = target_0;
                    break;
                default:
                    target = target_1;
                    break;
            }
            break;
        case 1:
            switch (event) {
                case 0:
                    target = target_1;
                    break;
                default:
                    target = target_2;
                    break;
            }
            break;
        default:
            target = target_2;
            break;
    }
    target();
}

#ifndef __SMARTDESK_PROTOCOL_H
#define __SMARTDESK_PROTOCOL_H

#include "sys.h"

void SmartDesk_Init(void);
void SmartDesk_SendBoot(void);
void SmartDesk_Poll(void);
void SmartDesk_Tick(void);

#endif

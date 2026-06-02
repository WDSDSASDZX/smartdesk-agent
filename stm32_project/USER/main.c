#include "sys.h"
#include "delay.h"
#include "usart.h"
#include "led.h"
#include "smartdesk_protocol.h"

/************************************************
 ALIENTEK 阿波罗STM32F7开发板 实验1
 跑马灯实验-HAL库版本
 技术支持：www.openedv.com
 淘宝店铺：http://eboard.taobao.com 
 关注微信公众平台微信号："正点原子"，免费获取STM32资料。
 广州市星翼电子科技有限公司  
 作者：正点原子 @ALIENTEK
************************************************/


int main(void)
{
    Cache_Enable();                 //打开L1-Cache
    HAL_Init();				        //初始化HAL库
    Stm32_Clock_Init(432,25,2,9);   //设置时钟,216Mhz 
    delay_init(216);                //延时初始化
	uart_init(115200);		        //串口初始化
    LED_Init();                     //初始化LED
    SmartDesk_Init();               //初始化智能桌面执行端状态
    SmartDesk_SendBoot();           //上电握手信息
    while(1)
    {
        SmartDesk_Poll();           //处理电脑/智能体发来的串口命令
        SmartDesk_Tick();           //维护提醒/告警状态灯
        delay_ms(10);
    }
}


/*使用寄存器操作实现跑马灯
int main(void)
{ 
    Cache_Enable();                 //打开L1-Cache
    HAL_Init();				        //初始化HAL库
    Stm32_Clock_Init(432,25,2,9);   //设置时钟,216Mhz 
    delay_init(216);                //延时初始化
	uart_init(115200);		        //串口初始化
    LED_Init();      
	while(1)
	{
      GPIOB->BSRR=GPIO_PIN_1;      //LED0亮
	  GPIOB->BSRR=GPIO_PIN_0<<16;  //LED1灭
	  delay_ms(500);               //延时500ms
      GPIOB->BSRR=GPIO_PIN_1<<16;  //LED0灭
	  GPIOB->BSRR=GPIO_PIN_0;      //LED1亮
	  delay_ms(500);               //延时500ms
	 }
 }	

*/



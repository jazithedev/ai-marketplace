<?php

declare(strict_types=1);

namespace App\Module\Order\Application;

use App\Module\Order\Contract\OrderPlacedNotice;
use App\Module\Order\Domain\OrderRepository;
use App\Module\Shared\Application\EventBus;

final readonly class PlaceOrderHandler
{
    public function __construct(
        private OrderRepository $orders,
        private EventBus $events,
    ) {
    }

    public function __invoke(PlaceOrder $command): void
    {
        $this->orders->save($command->order);

        $this->events->publish(new OrderPlacedNotice(
            orderId: $command->order->id->value,
            total: $command->order->total,
        ));
    }
}

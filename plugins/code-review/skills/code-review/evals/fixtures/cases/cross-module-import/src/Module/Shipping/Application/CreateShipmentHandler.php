<?php

declare(strict_types=1);

namespace App\Module\Shipping\Application;

use App\Module\Order\Domain\OrderId;
use App\Module\Order\Domain\OrderRepository;

final readonly class CreateShipmentHandler
{
    public function __construct(
        private OrderRepository $orders,
        private CarrierGateway $carrier,
    ) {
    }

    public function __invoke(CreateShipment $command): void
    {
        $order = $this->orders->get(new OrderId($command->orderId));

        $this->carrier->book(address: $order->deliveryAddress, weightInGrams: $command->weightInGrams);
    }
}

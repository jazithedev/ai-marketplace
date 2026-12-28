<?php

declare(strict_types=1);

namespace App\Module\Order\Contract;

final readonly class OrderDetails
{
    public function __construct(
        public string $orderId,
        public string $customerEmail,
        public string $deliveryAddress,
    ) {
    }
}

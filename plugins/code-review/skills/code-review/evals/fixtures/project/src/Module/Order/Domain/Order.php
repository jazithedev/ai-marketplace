<?php

declare(strict_types=1);

namespace App\Module\Order\Domain;

use App\Module\Shared\Domain\Money;

final readonly class Order
{
    public function __construct(
        public OrderId $id,
        public string $customerEmail,
        public string $deliveryAddress,
        public Money $total,
    ) {
    }
}

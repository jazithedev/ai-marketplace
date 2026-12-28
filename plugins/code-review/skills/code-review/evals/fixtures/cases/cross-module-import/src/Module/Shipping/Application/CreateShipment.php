<?php

declare(strict_types=1);

namespace App\Module\Shipping\Application;

final readonly class CreateShipment
{
    public function __construct(
        public string $orderId,
        public int $weightInGrams,
    ) {
    }
}

<?php

declare(strict_types=1);

namespace App\Module\Shipping\Domain\Event;

final readonly class OrderShipped
{
    public function __construct(
        public string $orderId,
        public TrackingCode $trackingCode,
    ) {
    }
}
